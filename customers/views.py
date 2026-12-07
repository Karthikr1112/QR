import csv
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .crypto import hash_phone, normalize_phone
from .forms import CustomerCheckInEditForm, CustomerCheckInForm
from .models import CustomerCheckIn
from .qr_utils import generate_qr_png, generate_qr_svg, get_checkin_url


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
    week_ago = today - timedelta(days=7)

    total_count = CustomerCheckIn.objects.count()
    today_count = CustomerCheckIn.objects.filter(created_at__date=today).count()
    week_count = CustomerCheckIn.objects.filter(created_at__date__gte=week_ago).count()
    with_address_count = CustomerCheckIn.objects.exclude(address="").count()
    without_address_count = max(total_count - with_address_count, 0)
    recent_checkins = CustomerCheckIn.objects.all()[:6]

    daily_labels = []
    daily_counts = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        daily_labels.append(day.strftime("%b %d"))
        daily_counts.append(CustomerCheckIn.objects.filter(created_at__date=day).count())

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
    show_phones = request.GET.get("reveal", "1") != "0"

    qs = CustomerCheckIn.objects.all()
    if query:
        normalized_query_phone = normalize_phone(query)
        filter_q = Q(name__icontains=query) | Q(address__icontains=query)
        if normalized_query_phone:
            filter_q |= Q(phone_hash=hash_phone(normalized_query_phone))
        qs = qs.filter(filter_q)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "customers/records.html",
        {
            "active_nav": "records",
            "page_obj": page_obj,
            "query": query,
            "show_phones": show_phones,
            "total_matching": qs.count(),
        },
    )


@login_required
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


@login_required
@require_POST
def record_delete_view(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete a customer record."""
    record = get_object_or_404(CustomerCheckIn, pk=pk)
    name = record.name
    record.delete()
    messages.success(request, f"Deleted record for {name}.")
    return redirect("customers:records")


@login_required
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


@login_required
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
