from django import template

register = template.Library()


@register.filter
def br(value):
    return "R$ " + format(value, ",.2f").translate(str.maketrans(",.", ".,"))
