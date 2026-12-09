import csv
from datetime import datetime, time, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .crypto import hash_phone, normalize_phone
from .forms import CustomerCheckInEditForm, CustomerCheckInForm
from .models import CustomerCheckIn
from .qr_utils import generate_qr_png, generate_qr_svg, get_checkin_url


def is_admin_user(user) -> bool:
    return bool(user and user.is_authenticated and (user.is_superuser or user.is_staff))


def admin_required(view_func):
    """Allow only staff/superuser admins; return 403 for standard user accounts."""

    @login_required
    @wraps(view_func)
    def _wrapped(request: HttpRequest, *args, **kwargs):
        if not is_admin_user(request.user):
            raise PermissionDenied("Administrator access required.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def checkin_view(request: HttpRequest) -> HttpResponse:
    """Public mobile-first check-in form opened by scanning the static QR."""
    if request.method == "POST":
        form = CustomerCheckInForm(request.POST)
        if form.is_valid():
            record = form.save()
            request.session["last_checkin_name"] = record.name
            return redirect("customers:thank_you")
    else:
        form = CustomerCheckInForm()

    return render(request, "customers/checkin.html", {"form": form})


def checkin_success_view(request: HttpRequest) -> HttpResponse:
    """Confirmation screen shown after a customer submits the QR form."""
    customer_name = request.session.pop("last_checkin_name", "")
    return render(
        request,
        "customers/thank_you.html",
        {"customer_name": customer_name},
    )


def qr_png_view(request: HttpRequest) -> HttpResponse:
    """Return the static QR code as a downloadable/embeddable PNG."""
    url = get_checkin_url(request)
    png_bytes = generate_qr_png(url)
    response = HttpResponse(png_bytes, content_type="image/png")
    if request.GET.get("download") == "1":
        response["Content-Disposition"] = 'attachment; filename="store-qr-code.png"'
    return response


def qr_svg_view(request: HttpRequest) -> HttpResponse:
    """Return the static QR code as a crisp vector SVG."""
    url = get_checkin_url(request)
    svg_bytes = generate_qr_svg(url)
    response = HttpResponse(svg_bytes, content_type="image/svg+xml")
    if request.GET.get("download") == "1":
        response["Content-Disposition"] = 'attachment; filename="store-qr-code.svg"'
    return response


@login_required
def dashboard_view(request: HttpRequest) -> HttpResponse:
    """Overview dashboard with KPI metrics, recent submissions, and QR summary."""
    today = timezone.localdate()
    tz = timezone.get_current_timezone()
    week_start = timezone.make_aware(datetime.combine(today - timedelta(days=6), time.min), tz)
    today_start = timezone.make_aware(datetime.combine(today, time.min), tz)
    tomorrow_start = today_start + timedelta(days=1)

    day_ranges = []
    agg_kwargs = {
        "total_count": Count("id"),
        "today_count": Count("id", filter=Q(created_at__gte=today_start, created_at__lt=tomorrow_start)),
        "week_count": Count("id", filter=Q(created_at__gte=week_start, created_at__lt=tomorrow_start)),
        "with_address_count": Count("id", filter=~Q(address="")),
    }
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_start = timezone.make_aware(datetime.combine(day, time.min), tz)
        day_end = day_start + timedelta(days=1)
        key = f"day_{offset}"
        day_ranges.append((day.strftime("%b %d"), key))
        agg_kwargs[key] = Count("id", filter=Q(created_at__gte=day_start, created_at__lt=day_end))

    stats = CustomerCheckIn.objects.aggregate(**agg_kwargs)
    total_count = stats["total_count"]
    today_count = stats["today_count"]
    week_count = stats["week_count"]
    with_address_count = stats["with_address_count"]
    without_address_count = max(total_count - with_address_count, 0)
    recent_checkins = CustomerCheckIn.objects.all()[:6]

    daily_labels = [label for label, _ in day_ranges]
    daily_counts = [stats[key] for _, key in day_ranges]

    return render(
        request,
        "customers/dashboard.html",
        {
            "active_nav": "dashboard",
            "total_count": total_count,
            "today_count": today_count,
            "week_count": week_count,
            "with_address_count": with_address_count,
            "without_address_count": without_address_count,
            "daily_labels": daily_labels,
            "daily_counts": daily_counts,
            "recent_checkins": recent_checkins,
        },
    )


@login_required
def records_view(request: HttpRequest) -> HttpResponse:
    """Dedicated customer records page with search, pagination, reveal toggle, and CSV export."""
    query = (request.GET.get("q") or "").strip()
    show_phones = is_admin_user(request.user) and (request.GET.get("reveal") == "1")

    qs = CustomerCheckIn.objects.all()
    if query:
        normalized_query_phone = normalize_phone(query)
        filter_q = Q(name__icontains=query) | Q(address__icontains=query)
        if normalized_query_phone:
            filter_q |= Q(phone_hash=hash_phone(normalized_query_phone))
        qs = qs.filter(filter_q)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    elided_pages = paginator.get_elided_page_range(
        page_obj.number, on_each_side=1, on_ends=1
    )

    return render(
        request,
        "customers/records.html",
        {
            "active_nav": "records",
            "page_obj": page_obj,
            "elided_pages": elided_pages,
            "query": query,
            "show_phones": show_phones,
            "total_matching": page_obj.paginator.count,
        },
    )


@admin_required
def record_edit_view(request: HttpRequest, pk: int) -> HttpResponse:
    """Edit an existing customer record and re-encrypt the mobile number."""
    record = get_object_or_404(CustomerCheckIn, pk=pk)
    if request.method == "POST":
        form = CustomerCheckInEditForm(request.POST)
        if form.is_valid():
            form.update(record)
            messages.success(request, f"Updated record for {record.name}.")
            return redirect("customers:records")
    else:
        form = CustomerCheckInEditForm(
            initial={
                "name": record.name,
                "phone": record.phone,
                "address": record.address,
            }
        )

    return render(
        request,
        "customers/record_edit.html",
        {
            "active_nav": "records",
            "record": record,
            "form": form,
        },
    )


@admin_required
@require_POST
def record_delete_view(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete a customer record."""
    record = get_object_or_404(CustomerCheckIn, pk=pk)
    name = record.name
    record.delete()
    messages.success(request, f"Deleted record for {name}.")
    return redirect("customers:records")


@admin_required
def dashboard_export_csv(request: HttpRequest) -> HttpResponse:
    """Export all customer check-ins as CSV with decrypted phone numbers."""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="customer-checkins.csv"'

    writer = csv.writer(response)
    writer.writerow(["ID", "Name", "Mobile Number", "Address", "Submitted At"])

    for item in CustomerCheckIn.objects.all().iterator():
        writer.writerow(
            [
                item.id,
                item.name,
                item.phone,
                item.address,
                timezone.localtime(item.created_at).strftime("%Y-%m-%d %H:%M:%S"),
            ]
        )
    return response


@admin_required
def qr_poster_view(request: HttpRequest) -> HttpResponse:
    """Dedicated A4 printable wall poster displaying the single static QR code."""
    return render(
        request,
        "customers/qr_poster.html",
        {
            "active_nav": "qr_poster",
            "qr_target_url": get_checkin_url(request),
        },
    )
