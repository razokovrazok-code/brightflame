"""Bir nechta modulda ishlatiladigan umumiy yordamchilar."""
import csv
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse


def role_required(*roles):
    """Funksiyali view uchun: kirmagan foydalanuvchi — login sahifasiga, ruxsatsiz rol — 403."""
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


def csv_response(filename, header, rows, bom=True):
    """UTF-8 CSV fayl; BOM — Excel o'zbek/rus harflarini to'g'ri ochishi uchun."""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    if bom:
        response.write('﻿')
    writer = csv.writer(response)
    writer.writerow(header)
    writer.writerows(rows)
    return response
