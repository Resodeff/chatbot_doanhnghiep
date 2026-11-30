import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

log = logging.getLogger(__name__)

SINGLE_TIMEOUT = 60    # embed 1 sản phẩm thường chỉ vài giây
REINDEX_TIMEOUT = 300  # reindex toàn bộ 3.211 sản phẩm mất vài phút


def _api_base():
    return settings.CHATBOT_API_URL.rstrip("/")


def _post(path, payload, timeout):
    url = _api_base() + path
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:300]
        raise RuntimeError(f"FastAPI trả lỗi {e.code}: {detail}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise RuntimeError(f"Không gọi được FastAPI ({url}): {e}") from e


def product_payload(lk):
    """Dict 1 sản phẩm đúng shape mà indexer._make_full_text() đọc.
    Gọi SAU KHI lk (và bảng thông số con) đã lưu xong, vì tom_tat
    lấy từ bảng con (CPU/Mainboard/RAM/...)."""
    return {
        "id": lk.id,
        "loai": lk.loai,
        "ten": lk.ten,
        "hang": lk.hang or "",
        "gia_hien_tai": float(lk.gia_hien_tai),
        "tom_tat": lk.tom_tat or "",
        "anh_dai_dien": lk.anh_dai_dien or "",
    }


def sync_product(lk):
    """Đồng bộ 1 sản phẩm vừa thêm/sửa vào Chroma. Trả (ok, message)."""
    try:
        data = _post("/products/upsert", product_payload(lk), SINGLE_TIMEOUT)
    except RuntimeError as e:
        log.warning("Đồng bộ sản phẩm %s thất bại: %s", lk.id, e)
        return False, str(e)
    n = data.get("chunks", "?")
    return True, f"Đã đồng bộ vào vector DB ({n} chunk)."


def delete_product_from_vector(product_id):
    """Xóa mọi chunk của 1 sản phẩm khỏi Chroma. Trả (ok, message)."""
    try:
        data = _post("/products/delete",
                     {"product_id": str(product_id)}, SINGLE_TIMEOUT)
    except RuntimeError as e:
        log.warning("Xóa sản phẩm %s khỏi vector DB thất bại: %s", product_id, e)
        return False, str(e)
    return True, f"Đã xóa khỏi vector DB ({data.get('deleted', '?')} chunk)."


def reindex_all():
    """Nạp lại toàn bộ sản phẩm vào Chroma. Trả (ok, message)."""
    try:
        data = _post("/reindex", {}, REINDEX_TIMEOUT)
    except RuntimeError as e:
        log.warning("Reindex thất bại: %s", e)
        return False, str(e)
    return True, (f"Đã nạp {data.get('products', '?')} sản phẩm "
                  f"({data.get('indexed', '?')} chunk) vào Chroma.")


def chroma_status():
    """Số document trong Chroma qua GET /health (để hiện ở trang quản lý).
    Trả số int, hoặc None nếu FastAPI không trả lời — trang quản lý
    không được vỡ chỉ vì FastAPI đang tắt."""
    try:
        with urllib.request.urlopen(_api_base() + "/health", timeout=5) as r:
            n = json.loads(r.read() or b"{}").get("chroma_documents")
    except Exception as e:
        log.debug("Không lấy được /health: %s", e)
        return None
    return n if isinstance(n, int) and n >= 0 else None