# Đồ án 3: Tự động hóa mạng trên nền container (K = 4727)

Cần Docker Engine 28 trở lên và Docker Compose v2. Chạy mọi lệnh trong thư mục này, trên shell Linux (WSL2, Linux hoặc macOS).

Dán từng dòng lệnh một: khi dán cả khối, `docker compose exec` nuốt các dòng phía sau nên chúng không chạy.

## 1. Đặt mật khẩu router

```bash
read -rsp "NET_PASS: " NET_PASS; echo; export NET_PASS
```

Mật khẩu chỉ nằm trong biến môi trường. Mỗi cửa sổ terminal mới phải đặt lại, với cùng giá trị.

## 2. Dựng mô hình

```bash
docker compose up -d --build
docker compose ps
```

## 3. Cấu hình và kiểm tra

```bash
docker compose exec netauto python3 scripts/backup.py
docker compose exec netauto python3 scripts/deploy.py --dry-run
docker compose exec netauto python3 scripts/deploy.py
docker compose exec netauto python3 scripts/verify.py --save
```

Kết quả cuối phải là `RESULT: PASS`. OSPF cần khoảng 40 giây để hội tụ, `verify.py` tự thử lại trong lúc chờ.

## 4. Kiểm tra đầu-cuối

```bash
docker compose exec h1 ping -c 3 10.147.127.74
docker compose exec h1 wget -qO- http://10.147.127.138
docker compose exec h1 traceroute -n 10.147.127.138
```

## 5. Dừng mô hình

```bash
docker compose down
```

## Cấu trúc

| Đường dẫn | Nội dung |
| --- | --- |
| `compose.yaml` | 7 container, 7 mạng |
| `router/`, `netauto/` | image router và máy điều khiển |
| `web/index.html` | trang web của srv3 |
| `scripts/inventory.yaml` | dữ liệu riêng của từng router |
| `scripts/templates/router.j2` | template cấu hình |
| `scripts/deploy.py`, `verify.py`, `backup.py` | áp dụng, kiểm tra, sao lưu |
| `tools/` | sinh cấu hình theo MSSV, đo sự cố, đóng gói |
