from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.contrib.auth.models import User
from django.forms.models import model_to_dict
from django.core.exceptions import ObjectDoesNotExist
from django.core.serializers.json import DjangoJSONEncoder
import threading
import json
from datetime import datetime, date
from decimal import Decimal

from .models import AuditLog, Document, SystemConfig, UploadQueue, UserSession

# Thread-local storage for request data
_thread_locals = threading.local()

def set_current_request(request):
    """Store current request in thread-local storage"""
    _thread_locals.request = request

def get_current_request():
    """Get current request from thread-local storage"""
    return getattr(_thread_locals, 'request', None)

def get_client_ip(request):
    """Extract client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def get_model_changes(old_instance, new_instance):
    """Compare old and new model instances to get changes"""
    changes = {}
    
    if old_instance is None:
        # New object creation
        return {'action': 'created', 'new_values': model_to_dict(new_instance)}
    
    old_dict = model_to_dict(old_instance)
    new_dict = model_to_dict(new_instance)
    
    for field, new_value in new_dict.items():
        old_value = old_dict.get(field)
        if old_value != new_value:
            changes[field] = {
                'old': old_value,
                'new': new_value
            }
    
    return changes

def serialize_for_json(obj):
    """Convert datetime and other non-JSON serializable objects to string"""
    from django.db.models.fields.files import FieldFile
    import uuid
    
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    elif isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, uuid.UUID):
        # Handle UUID objects
        return str(obj)
    elif isinstance(obj, FieldFile):
        # Handle Django FileField objects
        return obj.name if obj else None
    elif hasattr(obj, 'pk'):  # Django model instance
        return str(obj.pk)
    elif isinstance(obj, dict):
        return {k: serialize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [serialize_for_json(item) for item in obj]
    else:
        return obj

@receiver(pre_save)
def store_old_instance(sender, instance, **kwargs):
    """Store old instance before save for comparison"""
    if sender._meta.app_label != 'documents':
        return
        
    if hasattr(instance, 'pk') and instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            instance._old_instance = old_instance
        except ObjectDoesNotExist:
            instance._old_instance = None
    else:
        instance._old_instance = None

@receiver(post_save)
def log_model_save(sender, instance, created, **kwargs):
    """Log model save operations"""
    if sender._meta.app_label != 'documents':
        return
    
    # Skip logging AuditLog itself to prevent recursion
    if sender == AuditLog:
        return
    
    request = get_current_request()
    user = request.user if request and request.user.is_authenticated else None
    
    action = 'create' if created else 'update'
    changes = {}
    
    if created:
        changes = {'action': 'created', 'new_values': serialize_for_json(model_to_dict(instance))}
    else:
        old_instance = getattr(instance, '_old_instance', None)
        changes = serialize_for_json(get_model_changes(old_instance, instance))
    
    # Create audit log entry
    AuditLog.objects.create(
        user=user,
        action=action,
        model_name=sender._meta.model_name,
        object_id=str(instance.pk),
        object_repr=str(instance)[:200],
        changes=serialize_for_json(changes),
        ip_address=get_client_ip(request) if request else None,
        user_agent=request.META.get('HTTP_USER_AGENT', '') if request else '',
        additional_data=serialize_for_json({
            'model_app': sender._meta.app_label,
            'model_verbose_name': str(sender._meta.verbose_name),
        })
    )

@receiver(post_delete)
def log_model_delete(sender, instance, **kwargs):
    """Log model delete operations"""
    if sender._meta.app_label != 'documents':
        return
    
    # Skip logging AuditLog itself to prevent recursion
    if sender == AuditLog:
        return
    
    request = get_current_request()
    user = request.user if request and request.user.is_authenticated else None
    
    # Create audit log entry
    AuditLog.objects.create(
        user=user,
        action='delete',
        model_name=sender._meta.model_name,
        object_id=str(instance.pk),
        object_repr=str(instance)[:200],
        changes=serialize_for_json({'deleted_values': model_to_dict(instance)}),
        ip_address=get_client_ip(request) if request else None,
        user_agent=request.META.get('HTTP_USER_AGENT', '') if request else '',
        additional_data=serialize_for_json({
            'model_app': sender._meta.app_label,
            'model_verbose_name': str(sender._meta.verbose_name),
        })
    )

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Log user login events and create/update user session"""
    from django.utils import timezone

    try:
        # Create or update user session
        session, created = UserSession.objects.get_or_create(
            session_key=request.session.session_key,
            defaults={
                'user': user,
                'ip_address': get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                'login_time': timezone.now(),
                'is_active': True,
            }
        )

        if not created:
            # Update existing session
            session.user = user
            session.login_time = timezone.now()
            session.logout_time = None
            session.is_active = True
            session.save()

        # Log the login event
        AuditLog.objects.create(
            user=user,
            action='login',
            model_name='user',
            object_id=str(user.pk),
            object_repr=user.username,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            additional_data=serialize_for_json({
                'session_key': request.session.session_key,
                'session_created': created,
            })
        )
    except Exception as e:
        # Log error but don't prevent login
        print(f"Error in user_logged_in signal: {e}")
        import traceback
        traceback.print_exc()

@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """Log user logout events and update user session"""
    from django.utils import timezone
    
    if user:  # user might be None for anonymous sessions
        # Update user session
        try:
            session = UserSession.objects.get(session_key=request.session.session_key)
            session.logout_time = timezone.now()
            session.is_active = False
            session.save()
        except UserSession.DoesNotExist:
            pass
        
        # Log the logout event
        AuditLog.objects.create(
            user=user,
            action='logout',
            model_name='user',
            object_id=str(user.pk),
            object_repr=user.username,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            additional_data=serialize_for_json({
                'session_key': request.session.session_key,
            })
        )

# Document-specific audit logging
@receiver(post_save, sender=Document)
def log_document_operations(sender, instance, created, **kwargs):
    """Log document-specific operations with additional context"""
    request = get_current_request()
    user = request.user if request and request.user.is_authenticated else None
    
    action = 'upload' if created else 'update'
    
    additional_data = {
        'document_type': instance.document_type.label if instance.document_type else '',
        'file_size': instance.file_size,
        'file_path': instance.file.name if instance.file else '',
        'motor_details': {
            'series': instance.series.label if instance.series else '',
            'efficiency': instance.efficiency.label if instance.efficiency else '',
            'output': str(instance.output) if instance.output else '',
            'pole': str(instance.pole) if instance.pole else '',
        }
    }
    
    # This will be handled by the general post_save signal above,
    # but we can add document-specific data here
    if hasattr(instance, '_audit_additional_data'):
        instance._audit_additional_data.update(additional_data)
    else:
        instance._audit_additional_data = additional_data