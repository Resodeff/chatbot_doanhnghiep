import logging

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms_quanly import LinhKienForm, get_spec_form
from .models import LinhKien, SPEC_MODELS
from . import sync_vector

log = logging.getLogger(__name__)

admin_required = user_passes_test(
    lambda u: u.is_active and (u.is_staff or getattr(u, "role", "") == "admin"),
    login_url="dang_nhap",
)


@admin_required
def quan_ly_list(request):
    loai = request.GET.get("loai", "")
    q = request.GET.get("q", "").strip()
    qs = LinhKien.objects.all()
    if loai in dict(LinhKien.LOAI):
        qs = qs.filter(loai=loai)
    if q:
        qs = qs.filter(Q(ten__icontains=q) | Q(hang__icontains=q))
    qs = qs.order_by("loai", "gia_hien_tai")
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "LinhKienMay/quan_ly/danh_sach.html", {
        "page": page, "loai_list": LinhKien.LOAI, "loai": loai, "q": q,
        "qs_str": params.urlencode(),
        "chroma_docs": sync_vector.chroma_status(),  # None nếu FastAPI tắt
    })


def _save_forms(lk_form, spec_form):
    """Lưu bảng cha + bảng con, rồi đồng bộ 1 sản phẩm vào Chroma."""
    lk = lk_form.save()
    spec = spec_form.save(commit=False)
    spec.linhkien = lk
    spec.save()
    # Đọc lại để tom_tat lấy đúng thông số con vừa lưu (dùng cho vector DB).
    lk = LinhKien.objects.select_related(*[c.lower() for c in SPEC_MODELS]).get(pk=lk.pk)
    ok, msg = sync_vector.sync_product(lk)
    return lk, ok, msg


@admin_required
def quan_ly_them(request):
    # Loại lấy từ ?loai= (khi admin đổi loại ở ô chọn trên form) hoặc từ POST.
    loai = request.POST.get("loai") or request.GET.get("loai", "CPU")
    if loai not in SPEC_MODELS:
        loai = "CPU"
    if request.method == "POST":
        lk_form = LinhKienForm(request.POST)
        spec_form = get_spec_form(loai, data=request.POST)
        if lk_form.is_valid() and spec_form is not None and spec_form.is_valid():
            lk, ok, msg = _save_forms(lk_form, spec_form)
            if ok:
                messages.success(request, f"Đã thêm “{lk.ten}”. {msg}")
            else:
                messages.warning(request,
                    f"Đã thêm “{lk.ten}” vào web nhưng CHƯA đồng bộ vector DB: {msg} "
                    "Bấm “Đồng bộ lại toàn bộ” sau khi FastAPI chạy lại.")
            return redirect("quan_ly")
    else:
        lk_form = LinhKienForm(initial={"loai": loai})
        spec_form = get_spec_form(loai)
    return render(request, "LinhKienMay/quan_ly/form.html", {
        "lk_form": lk_form, "spec_form": spec_form, "loai": loai,
        "loai_list": LinhKien.LOAI, "is_new": True, "title": "Thêm sản phẩm",
    })


@admin_required
def quan_ly_sua(request, pk):
    lk = get_object_or_404(LinhKien, pk=pk)
    loai = lk.loai
    spec_instance = lk.spec  # property trong models.py, None nếu thiếu bảng con
    if spec_instance is None:
        spec_instance = SPEC_MODELS[loai](linhkien=lk)
    if request.method == "POST":
        lk_form = LinhKienForm(request.POST, instance=lk)
        spec_form = get_spec_form(loai, data=request.POST, instance=spec_instance)
        if lk_form.is_valid() and spec_form.is_valid():
            lk, ok, msg = _save_forms(lk_form, spec_form)
            if ok:
                messages.success(request, f"Đã lưu “{lk.ten}”. {msg}")
            else:
                messages.warning(request,
                    f"Đã lưu “{lk.ten}” vào web nhưng CHƯA đồng bộ vector DB: {msg} "
                    "Bấm “Đồng bộ lại toàn bộ” sau khi FastAPI chạy lại.")
            return redirect("quan_ly")
    else:
        lk_form = LinhKienForm(instance=lk)
        spec_form = get_spec_form(loai, instance=spec_instance)
    return render(request, "LinhKienMay/quan_ly/form.html", {
        "lk_form": lk_form, "spec_form": spec_form, "loai": loai,
        "loai_list": LinhKien.LOAI, "is_new": False,
        "title": f"Sửa: {lk.ten[:60]}", "lk": lk,
    })


@admin_required
def quan_ly_xoa(request, pk):
    lk = get_object_or_404(LinhKien, pk=pk)
    if request.method == "POST":
        ten, pid = lk.ten, lk.pk
        lk.delete()  # CASCADE xóa luôn bảng thông số con
        ok, msg = sync_vector.delete_product_from_vector(pid)
        if ok:
            messages.success(request, f"Đã xóa “{ten}”. {msg}")
        else:
            messages.warning(request,
                f"Đã xóa “{ten}” khỏi web nhưng CHƯA xóa khỏi vector DB: {msg} "
                "Bấm “Đồng bộ lại toàn bộ” sau khi FastAPI chạy lại.")
        return redirect("quan_ly")
    return render(request, "LinhKienMay/quan_ly/xoa.html", {"lk": lk})


@admin_required
@require_POST
def quan_ly_reindex(request):
    ok, msg = sync_vector.reindex_all()
    if ok:
        messages.success(request, msg)
    else:
        messages.error(request, f"Đồng bộ lại thất bại: {msg}")
    return redirect("quan_ly")