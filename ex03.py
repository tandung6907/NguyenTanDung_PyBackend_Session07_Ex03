"""
PHÂN TÍCH BÀI TOÁN (I/O)

Input Schema (request body - OrderCreate):
    - product_id: int  (bắt buộc, phải tồn tại trong products_db)
    - quantity: int     (bắt buộc, phải > 0 và <= stock hiện có)

Kết quả mong đợi khi THÀNH CÔNG:
    - HTTP Status: 201 Created
    - Body: thông tin đơn hàng mới gồm id, product_id, product_name,
      quantity, total_price, và stock còn lại của sản phẩm sau khi trừ.

Kết quả mong đợi khi THẤT BẠI (theo từng loại lỗi):
    - product_id không tồn tại trong products_db:
        HTTP 404 Not Found, detail: "Product not found"
    - quantity <= 0 (bằng 0 hoặc âm):
        HTTP 400 Bad Request, detail: "Số lượng mua phải lớn hơn 0"
    - quantity > stock hiện có (vượt tồn kho):
        HTTP 400 Bad Request, detail: "Sản phẩm không đủ số lượng trong kho"

THIẾT KẾ CÁC BƯỚC XỬ LÝ (tuần tự, "đúng thì return - sai thì raise")

    Bước 1: Nhận request body (product_id, quantity) qua Pydantic model.
    Bước 2: Tìm sản phẩm trong products_db theo product_id.
            -> Nếu KHÔNG tìm thấy: raise HTTPException(404) NGAY, dừng xử lý.
    Bước 3: Kiểm tra quantity > 0.
            -> Nếu quantity <= 0: raise HTTPException(400,
               "Số lượng mua phải lớn hơn 0"), dừng xử lý.
    Bước 4: Kiểm tra quantity <= product["stock"].
            -> Nếu vượt tồn kho: raise HTTPException(400,
               "Sản phẩm không đủ số lượng trong kho"), dừng xử lý.
    Bước 5: Mọi điều kiện hợp lệ -> trừ bớt product["stock"] -= quantity.
    Bước 6: Tạo dict đơn hàng mới (tính total_price = price * quantity),
            append vào orders_db.
    Bước 7: Trả về response với status_code=status.HTTP_201_CREATED
            kèm thông tin đơn hàng vừa tạo.

    Sơ đồ luồng (dạng text):
    [Request] -> [Tìm product] --không thấy--> [raise 404]
                       |
                    thấy product
                       v
                [Check quantity > 0] --không--> [raise 400: "Số lượng..."]
                       |
                      đạt
                       v
              [Check quantity <= stock] --không--> [raise 400: "Không đủ kho"]
                       |
                      đạt
                       v
              [Trừ stock -> Tạo order -> Append orders_db]
                       |
                       v
                 [Return 201 Created]

"""

from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

products_db = [
    {"id": 101, "name": "Bàn phím cơ", "stock": 5, "price": 1200000.0},
    {"id": 102, "name": "Chuột Gaming", "stock": 2, "price": 600000.0},
]

orders_db = []


class OrderCreate(BaseModel):
    product_id: int
    quantity: int


@app.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(data: OrderCreate):
    product = next((p for p in products_db if p["id"] == data.product_id), None)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    if data.quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Số lượng mua phải lớn hơn 0",
        )

    if data.quantity > product["stock"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sản phẩm không đủ số lượng trong kho",
        )

    product["stock"] -= data.quantity

    new_order = {
        "id": len(orders_db) + 1,
        "product_id": product["id"],
        "product_name": product["name"],
        "quantity": data.quantity,
        "total_price": product["price"] * data.quantity,
    }
    orders_db.append(new_order)

    return {
        "message": "Tạo đơn hàng thành công",
        "order": new_order,
        "remaining_stock": product["stock"],
    }
