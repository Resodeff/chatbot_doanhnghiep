from django import forms

from .models import LinhKien, SPEC_MODELS


class LinhKienForm(forms.ModelForm):
    class Meta:
        model = LinhKien
        fields = ["loai", "ten", "hang", "gia_hien_tai", "gia_cu",
                  "phan_tram_giam", "anh_dai_dien"]
        labels = {
            "loai": "Loại",
            "ten": "Tên sản phẩm",
            "hang": "Hãng",
            "gia_hien_tai": "Giá bán (VNĐ)",
            "gia_cu": "Giá cũ (VNĐ, để trống nếu không giảm)",
            "phan_tram_giam": "% giảm",
            "anh_dai_dien": "Link ảnh đại diện",
        }
        widgets = {
            "ten": forms.TextInput(attrs={"placeholder": "VD: CPU Intel Core i5-12400F"}),
            "anh_dai_dien": forms.URLInput(attrs={"placeholder": "https://..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Đang sửa thì KHÓA loại: đổi loại = đổi luôn bảng thông số con.
        # Muốn đổi loại thì xóa rồi tạo mới.
        if self.instance and self.instance.pk:
            self.fields["loai"].disabled = True

    def clean(self):
        data = super().clean()
        gia = data.get("gia_hien_tai")
        gia_cu = data.get("gia_cu")
        if gia is not None and gia <= 0:
            self.add_error("gia_hien_tai", "Giá bán phải lớn hơn 0.")
        if gia and gia_cu and gia_cu <= gia:
            self.add_error("gia_cu", "Giá cũ phải lớn hơn giá bán (không thì khỏi nhập).")
        return data


def spec_form_class(loai):
    """Trả về ModelForm của bảng thông số con cho 1 loại (None nếu sai loại)."""
    model = SPEC_MODELS.get(loai)
    if model is None:
        return None
    return type(
        f"{model.__name__}Form",
        (forms.ModelForm,),
        {"Meta": type("Meta", (), {"model": model, "exclude": ["linhkien"]})},
    )


def get_spec_form(loai, data=None, instance=None):
    """Helper cho view: tạo spec form theo loại (data=None = form trống)."""
    cls = spec_form_class(loai)
    if cls is None:
        return None
    return cls(data, instance=instance) if data is not None else cls(instance=instance)