# 系统导航站

一个轻量系统导航网站，包含前台入口页和配置后台。页面入口数据来自 SQLite 数据库 `nav.db` 的 `systems` 表。

## 启动

```bash
python3 server.py
```

浏览器打开：

```text
http://127.0.0.1:18080
```

配置后台：

```text
http://127.0.0.1:18080/admin.html
```

如需临时指定其他端口：

```bash
NAV_SITE_PORT=19090 python3 server.py
```

如需指定监听地址或数据库路径：

```bash
NAV_SITE_HOST=0.0.0.0 NAV_DB_PATH=./data/nav.db python3 server.py
```

## Docker 部署

构建镜像：

```bash
docker build -t nav-site .
```

运行容器：

```bash
docker run -d \
  --name nav-site \
  -p 18080:18080 \
  -e NAV_ADMIN_USER=admin \
  -e NAV_ADMIN_PASSWORD='admin123' \
  -v "$PWD/data:/data" \
  nav-site
```

也可以使用 Docker Compose：

```bash
docker compose up -d
```

容器内默认配置：

- `NAV_SITE_HOST=0.0.0.0`
- `NAV_SITE_PORT=18080`
- `NAV_DB_PATH=/data/nav.db`

SQLite 数据库会持久化到宿主机的 `./data/nav.db`。

Docker Compose 默认后台账号：

```text
账号：admin
密码：admin123
```

## 后台账号

默认后台账号：

```text
账号：admin
密码：admin123
```

建议启动时通过环境变量改成自己的账号密码：

```bash
NAV_ADMIN_USER=admin NAV_ADMIN_PASSWORD='your-strong-password' python3 server.py
```

后台登录后会写入 HttpOnly 会话 Cookie，默认有效期 8 小时。

## 配置入口

首次启动会自动创建 `nav.db` 并写入示例数据。可以在配置后台维护，也可以用任意 SQLite 工具维护 `systems` 表。

```sql
INSERT INTO systems (name, url, icon, category, description, tag, sort_order, enabled)
VALUES ('财务系统', 'https://example.com/finance', 'wallet', '业务系统', '预算、付款与发票', '财务', 70, 1);
```

字段说明：

- `name`：入口名称
- `url`：子系统访问地址
- `icon`：Lucide 图标名称，例如 `wallet`、`users`、`chart-column`
- `category`：分组名称
- `description`：简短说明
- `tag`：卡片底部标签
- `sort_order`：排序值，越小越靠前

后台还支持维护：

- 前台导航名称
- 分组 Tab 字典及排序

## 接口

```text
GET /api/systems
GET /api/config
GET /api/admin/systems
GET /api/admin/config
PUT /api/admin/config
GET /api/admin/categories
POST /api/admin/categories
PUT /api/admin/categories/{id}
DELETE /api/admin/categories/{id}
POST /api/systems
PUT /api/systems/{id}
DELETE /api/systems/{id}
```

前台接口只返回 `enabled = 1` 的系统入口；后台接口返回全部入口。
