"""
URL configuration for documents app.
"""
from django.urls import path
from django.contrib import admin
from . import views

app_name = 'documents'

urlpatterns = [
    # Document list - redirect to admin changelist
    path('', admin.site.admin_view(lambda request: admin.site.index(request, extra_context={'app_label': 'documents'})), name='index'),
    
    # Bulk upload endpoints
    path('upload/', views.bulk_upload_view, name='bulk_upload'),
    path('upload/rejected/', views.rejected_uploads_view, name='rejected_uploads'),
    path('api/upload/', views.file_upload_api, name='file_upload_api'),
    path('api/process-queue/', views.process_upload_queue, name='process_upload_queue'),
    path('api/queue-status/', views.queue_status_api, name='queue_status_api'),
    
    # Secure file serving
    path('pdf/<uuid:document_id>/', views.serve_pdf, name='serve_pdf'),
    path('download/<uuid:document_id>/', views.serve_file_download, name='serve_file_download'),
    
    # System health monitoring endpoints
    path('health/', views.system_health_dashboard, name='system_health_dashboard'),
    path('api/health/', views.system_health_api, name='system_health_api'),
    path('activity/', views.activity_monitoring_view, name='activity_monitoring'),
    path('api/activity/', views.activity_monitoring_api, name='activity_monitoring_api'),
    path('database/', views.database_performance_view, name='database_performance'),
    path('api/database/', views.database_performance_api, name='database_performance_api'),
    path('performance/', views.performance_monitoring_view, name='performance_monitoring'),
    path('api/performance/', views.performance_monitoring_api, name='performance_monitoring_api'),
]