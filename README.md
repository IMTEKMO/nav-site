# Nav Site

一个轻量、简洁、可 Docker 部署的系统导航站。它适合内部门户、业务系统入口页、团队工具箱、项目交付导航页等场景：前台负责快速访问系统，后台负责维护入口、分组、图标和站点名称。

项目不依赖复杂后端框架，不需要独立数据库服务。配置数据存储在 SQLite 中，首次启动会自动生成默认演示数据，拿来就能跑。

## 亮点

- **开箱即用**：启动后自动初始化 SQLite 和演示入口。
- **内置配置后台**：维护系统入口、分组 Tab、站点名称和标题图标。
- **简洁扁平化界面**：适合内部门户和业务系统首页，不做厚重后台。
- **本地图标库**：无需外网 CDN，图标可搜索、可点击选择。
- **账号密码保护**：后台登录后使用 HttpOnly Cookie 会话。
- **Docker 友好**：内置 `Dockerfile` 和 `docker-compose.yml`，数据库可挂载持久化。
- **零外部服务依赖**：只需要 Python 标准库即可运行。

## 预览能力

前台导航页支持：

- 系统入口卡片展示
- 分组 Tab 筛选
- 名称、分组、描述、标签搜索
- 入口排序
- 站点名称和标题图标配置

配置后台支持：

- 新增、编辑、删除系统入口
- 配置入口图标、名称、描述、标签、排序、访问地址
- 维护分组 Tab 字典和分组排序
- 配置前台导航名称和导航图标

## 快速启动

```bash
python3 server.py
```

访问：

```text
http://127.0.0.1:18080
```

配置后台：

```text
http://127.0.0.1:18080/admin.html
```

默认后台账号：

```text
账号：admin
密码：admin123
```

## 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `NAV_SITE_HOST` | `127.0.0.1` | 服务监听地址 |
| `NAV_SITE_PORT` | `18080` | 服务监听端口 |
| `NAV_DB_PATH` | `./nav.db` | SQLite 数据库路径 |
| `NAV_ADMIN_USER` | `admin` | 后台登录账号 |
| `NAV_ADMIN_PASSWORD` | `admin123` | 后台登录密码 |

示例：

```bash
NAV_SITE_HOST=0.0.0.0 NAV_SITE_PORT=19090 NAV_DB_PATH=./data/nav.db python3 server.py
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
  -e NAV_ADMIN_PASSWORD=admin123 \
  -v "$PWD/data:/data" \
  nav-site
```

使用 Docker Compose：

```bash
docker compose up -d
```

容器默认配置：

- `NAV_SITE_HOST=0.0.0.0`
- `NAV_SITE_PORT=18080`
- `NAV_DB_PATH=/data/nav.db`

SQLite 数据库会持久化到宿主机：

```text
./data/nav.db
```

## 数据与默认演示内容

首次启动时，如果数据库不存在或为空，系统会自动创建：

- 示例系统入口
- 示例分组 Tab
- 默认前台导航名称
- 默认前台导航图标

本仓库不会提交本地 `nav.db`，避免把个人配置或内网地址误发布到开源仓库。部署时会自动生成新的演示数据库。

## 配置后台

后台地址：

```text
/admin.html
```

后台默认使用账号密码登录。登录成功后写入 HttpOnly Cookie，会话默认有效期 8 小时。

生产环境建议通过环境变量修改默认密码：

```bash
NAV_ADMIN_USER=admin NAV_ADMIN_PASSWORD='your-strong-password' python3 server.py
```

## API

前台接口：

```text
GET /api/config
GET /api/systems
```

后台接口：

```text
GET    /api/admin/systems
POST   /api/systems
PUT    /api/systems/{id}
DELETE /api/systems/{id}

GET    /api/admin/config
PUT    /api/admin/config

GET    /api/admin/categories
POST   /api/admin/categories
PUT    /api/admin/categories/{id}
DELETE /api/admin/categories/{id}
```

认证接口：

```text
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
```

## 适合场景

- 企业内部系统导航
- 项目交付入口页
- 团队工具箱
- SaaS 管理入口聚合
- 内网服务书签页
- 小团队自托管门户

## 技术栈

- Python 标准库 HTTP Server
- SQLite
- 原生 HTML / CSS / JavaScript
- Docker / Docker Compose

## License

MIT
