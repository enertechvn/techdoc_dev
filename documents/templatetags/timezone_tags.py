from django import template
from datetime import timedelta

register = template.Library()

@register.filter
def utc_plus_7(value):
    """Convert UTC datetime to UTC+7 timezone"""
    if value:
        return value + timedelta(hours=7)
    return value

@register.filter
def local_date(value, format_string='d/m/y H:i'):
    """Display datetime in UTC+7 with custom format"""
    if value:
        local_time = value + timedelta(hours=7)
        # Convert Django date format to Python strftime format
        format_map = {
            'd/m/y H:i': '%d/%m/%y %H:%M',
            'M d, Y g:i A': '%b %d, %Y %I:%M %p'
        }
        python_format = format_map.get(format_string, format_string)
        return local_time.strftime(python_format)
    return '-'