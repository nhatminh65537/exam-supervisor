"""
Client package — TCP socket client với customtkinter UI.

Kiến trúc: MVC nhẹ (View → Controller → Network).

Thư mục:
- network/:     TCP socket wrapper, import shared.protocol trực tiếp
- controllers/: Event logic cho từng màn hình
- views/:       CTk frames (upload, assign, result)
- models/:      Dataclass DTOs
- assets/:      Icon, images
"""
