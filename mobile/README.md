# 艾瑞德评价 · 移动端（uni-app x）

综合素质评价系统的移动端工程，与 `app/`（FastAPI 网页端）共用同一套后端 API。

## 技术选型

- **uni-app x**（HBuilderX 5.41+），页面为 `.uvue`，脚本用 `uts`/TypeScript，组合式 API
- 一套代码可发行到：Web / 微信小程序 / Android / iOS / 鸿蒙
- 认证方式为无状态 Bearer Token，与网页端的 Cookie Session 互不影响，可同时登录

## 目录结构

```
mobile/
├─ App.uvue                     应用入口
├─ manifest.json                应用配置（包名、权限、各端参数）
├─ pages.json                   页面路由与 tabBar
├─ pages/
│  ├─ login/login.uvue          登录
│  ├─ evaluate/evaluate.uvue    学生点评（选学生、选行为、拍照、提交）
│  ├─ records/records.uvue      点评记录（筛选、分页、撤销）
│  └─ me/me.uvue                我的（资料、统计、改密码、退出）
└─ utils/api.uts                请求封装、Token 存取、图片 URL 拼装、照片上传
```

## 后端 API

统一前缀 `/api/v1`，返回 `{"ok": true, "data": ...}` 或 `{"ok": false, "message": "..."}`。
除登录外均需请求头 `Authorization: Bearer <token>`。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/auth/login` | 登录，返回 token + 用户信息 |
| GET | `/auth/me` | 当前用户 |
| POST | `/auth/password` | 修改密码（`old_password`、`new_password`） |
| GET | `/classes` | 我可点评的班级 |
| GET | `/classes/{id}/students` | 班级学生（含红花数） |
| GET | `/classes/{id}/indicators` | 班级评价指标树 |
| POST | `/uploads/photo` | 上传单张照片，返回 `path`/`thumb`/`url` |
| POST | `/evaluations` | 提交点评（`class_id`、`student_ids`、`indicator_ids`、`comment`、`photo_paths`） |
| GET | `/evaluations` | 点评记录（`status`、`page`、`size`） |
| POST | `/evaluations/{id}/revoke` | 撤销点评 |
| GET | `/stats/overview` | 我的点评概览（今日/本周/累计） |
| GET | `/media/{path}` | 图片访问，支持 `?token=`（`<image>` 无法带请求头） |

## 本地运行

1. 启动后端（网页端同一套服务）：

   ```
   tools\run_server.bat
   ```

2. 用 HBuilderX 打开 `mobile` 目录（**需先登录 DCloud 账号**，免费）
3. 菜单「运行 → 运行到浏览器」，或命令行：

   ```
   cd E:\Tools\HBuilderX
   cli.exe publish web --project E:\PycharmProjects\comprehensive_quality\mobile --webTitle 艾瑞德评价
   ```

4. 产物在 `mobile/unpackage/dist/build/web`

## 服务器地址

`utils/api.uts` 顶部的 `BASE_URL` 是后端地址，默认指向局域网：

```ts
export const BASE_URL: string = 'http://192.168.31.203:8000'
```

- **局域网调试**：保持局域网 IP，手机与服务器在同一 WiFi
- **Web 同域部署**：改为 `''`，走相对路径，无需跨域
- **正式环境**：改成 HTTPS 域名（小程序强制要求）

## 各端发行

| 端 | 命令/方式 | 前置条件 |
| --- | --- | --- |
| Web | `cli publish web` | 无 |
| 微信小程序 | `cli publish mp-weixin --appid wx...` | 小程序账号、备案、类目 |
| Android | `cli pack --platform android` | 云打包额度、包名、证书 |
| iOS | `cli pack --platform ios` | Apple 开发者账号（$99/年）、p12、profile |

## 与网页端的差异

- 网页端的 `evaluate.html` 用表单提交 + 重定向；移动端用 JSON 接口，提交后原地清空
- 点评时间统一取提交时刻，两端一致
- 照片先上传拿 `path`，再随点评一起提交，避免大表单失败重传
- 权限规则复用 `app/core/permissions.py`，两端判断一致
