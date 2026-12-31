from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache

from ..models import BusinessProfile, ProposalImage


def jpeg(data):
    if not data:
        raise Http404
    return HttpResponse(bytes(data), content_type="image/jpeg")


@login_required
@never_cache
def logo(request):
    return jpeg(get_object_or_404(BusinessProfile, owner=request.user).logo_data)


@never_cache
def attachment(request, code, position):
    image = get_object_or_404(ProposalImage, proposal__token=code, position=position)
    return jpeg(image.data)
