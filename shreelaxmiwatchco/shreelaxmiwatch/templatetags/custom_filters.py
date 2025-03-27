from django import template

register = template.Library()

@register.filter
def replace_dash(value):
    if isinstance(value, str):
        return value.replace('-', ' to ')
    return value

from django import template

register = template.Library()

@register.filter
def multiply(value, arg):
    try:
        return value * arg
    except (TypeError, ValueError):
        return 0

@register.filter
def currency(value):
    """Format the value as currency."""
    try:
        return "₹ {:,.2f}".format(value)
    except (TypeError, ValueError):
        return "₹ 0.00"
    
