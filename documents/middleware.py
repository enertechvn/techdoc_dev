from .signals import set_current_request
from .models import UserSession
from django.utils import timezone

class AuditMiddleware:
    """Middleware to capture request information for audit logging and session tracking"""
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Store request in thread-local storage
        set_current_request(request)
        
        # Update user session activity
        if request.user.is_authenticated and request.session.session_key:
            try:
                session = UserSession.objects.get(session_key=request.session.session_key)
                
                # Update last activity
                session.last_activity = timezone.now()
                
                # Increment page views
                session.page_views += 1
                
                # Track document access
                if 'documents' in request.path and request.method == 'GET':
                    session.documents_accessed += 1
                
                # Track searches
                if 'search' in request.GET:
                    session.searches_performed += 1
                
                session.save(update_fields=['last_activity', 'page_views', 'documents_accessed', 'searches_performed'])
                
            except UserSession.DoesNotExist:
                pass
        
        response = self.get_response(request)
        
        # Clear request after response
        set_current_request(None)
        
        return response