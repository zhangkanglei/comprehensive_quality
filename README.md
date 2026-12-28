# 艾瑞德学校 · 学生综合素质评价系统

一套面向小学的「日常点评 → 数据沉淀 → 成长档案」一体化系统。教师用手机或电脑几分钟完成一次点评，系统自动累计小红花、生成五维雷达与趋势图，学期末一键导出可打印的 A4 成长档案 PDF。

技术栈：FastAPI + MySQL 8 + SQLAlchemy 2 + Jinja2 + Bootstrap 5 + ECharts 5 + Playwright。

---

## 一、功能清单

### 1. 三级指标体系（五育并举）
- 一级维度：品德发展、学业发展、身心健康、艺术审美、劳动实践
- 二级素养：每个一级维度下的具体素养项
- 三级行为：可点选的具体行为描述，分「表扬」和「待改进」两类，各自带默认小红花分值
- 指标模板按「班级 → 年级 → 全校」优先级生效，支持复制、启停、排序

### 2. 教师日常点评
- 按班级选学生（支持多选批量点评）
- 按五育浏览行为标签，表扬绿色、待改进橙色
- 填写点评内容、上传现场照片（自动压缩、生成缩略图）
- 一次提交可混合表扬与待改进，小红花按行为自动累计
- 点评记录可查询、可撤销（撤销同步回滚小红花）

### 3. 多维度统计
- 学生：五维雷达、行为分布、点评趋势（日/周/月）、成长关键词
- 班级：学生排名、维度分布、点评趋势
- 年级 / 全校：班级对比、教师点评排行、五育分布、月度趋势

### 4. 成长档案 PDF
- 一键生成单个学生档案，A4 竖版 7 页：封面、校长寄语、发展概况（雷达+维度分布）、成长轨迹（趋势+TOP 行为+类型占比）、照片墙、老师对我说、封底
- 支持批量导出 ZIP、多学生合并为一个 PDF
- 网页端提供同版式预览（`/archives/preview/{id}`）

### 5. 权限与审计
- 四种角色：超级管理员、学校管理员、年级管理员、教师
- 数据范围隔离：教师只能看自己任教的班级，年级管理员只能看本年级，越权访问返回 403
- 密码 bcrypt 哈希存储，不可逆
- 登录日志、操作日志（点评、撤销、导入导出、组织变更等）全量记录

### 6. 组织与基础数据
- 年级、班级、学生、教师账号管理
- 学生批量导入（Excel 模板）、导出
- 学期设置、学校品牌（校名、Logo、封面图、校长寄语、主题色）

---

## 二、目录结构

```
comprehensive_quality/
├── app/
│   ├── main.py                 # FastAPI 入口、中间件、异常处理
│   ├── core/                   # 配置、数据库、安全、权限、模板、Web 辅助
│   ├── models/__init__.py      # 17 张表的 ORM 定义
│   ├── routers/                # auth / dashboard / org / indicators / evaluation
│   │                           # / stats / archive / settings / media
│   ├── services/               # 统计、Excel、PDF、审计
│   ├── templates/              # 页面模板
│   ├── pdf_templates/          # 成长档案 A4 模板
│   ├── static/                 # css / js / vendor（bootstrap、echarts 本地化）
│   └── uploads/                # 头像、点评照片（按日期分目录）
├── tools/                      # 建表、初始化、造数、巡检脚本
├── .env                        # 真实配置（不进版本库）
├── .env.example                # 配置模板
├── requirements.txt
└── README.md
```

---

## 三、快速开始（Windows / 本地）

```powershell
cd E:\PycharmProjects\comprehensive_quality

# 1) 依赖
python -m pip install -r requirements.txt

# 2) 配置：复制模板后填写真实数据库
Copy-Item .env.example .env

# 3) 建表（幂等，只创建缺失的表，不会删除已有数据）
python tools/init_db.py --dry-run   # 先看将执行什么
python tools/init_db.py --apply

# 4) 造演示数据（可选，学校/年级/班级/学生/教师/指标/点评）
python tools/seed.py

# 5) 启动
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

浏览器打开 <http://127.0.0.1:8000>。

---

## 四、环境变量（.env）

| 变量 | 说明 |
| --- | --- |
| `MYSQL_HOST` / `MYSQL_PORT` | 数据库地址、端口 |
| `MYSQL_DATABASE` | 库名，默认 `comprehensive_quality` |
| `MYSQL_USER` / `MYSQL_PASSWORD` | 应用账号（建议最小权限，见下） |
| `MYSQL_ADMIN_USER` / `MYSQL_ADMIN_PASSWORD` | 仅建库建表时使用，日常运行不需要 |
| `APP_NAME` | 系统名称，显示在侧边栏与 PDF |
| `APP_ENV` | `production` / `development` |
| `SECRET_KEY` | 会话签名密钥，生产环境务必改为随机长串 |
| `SESSION_MAX_AGE` | 登录态有效期（秒），默认 315360000（10 年）。不主动退出就一直保持登录，每次访问自动续期，支持多端同时登录 |
| `UPLOAD_DIR` | 上传目录，默认 `app/uploads` |
| `MAX_UPLOAD_MB` | 单张图片上限，默认 8MB |
| `BASE_URL` | 对外访问地址，用于生成绝对链接 |
| `TIMEZONE` | 默认 `Asia/Shanghai` |

### 数据库账号建议

生产环境不要用 root 跑应用。仓库里 `tools/create_app_user.py` 会创建只对本库有权限的账号：

```sql
CREATE USER 'cq_app'@'%' IDENTIFIED BY '强密码';
GRANT SELECT, INSERT, UPDATE, DELETE ON comprehensive_quality.* TO 'cq_app'@'%';
FLUSH PRIVILEGES;
```

---

## 五、数据表（17 张，统一 `cq_` 前缀）

| 表 | 用途 |
| --- | --- |
| `cq_school` | 学校信息、品牌配置 |
| `cq_user` | 用户（管理员 / 教师），bcrypt 密码 |
| `cq_user_grade` | 年级管理员与年级的对应关系 |
| `cq_grade` | 年级 |
| `cq_class` | 班级（隶属年级，含班主任） |
| `cq_student` | 学生（学号、性别、班级、状态、头像） |
| `cq_teaching` | 任课关系（教师—班级—学科—是否班主任） |
| `cq_template` | 指标模板 |
| `cq_template_apply` | 模板适用范围（全校 / 年级 / 班级） |
| `cq_indicator` | 三级指标（一级、二级、三级行为、表扬/待改进、默认红花） |
| `cq_semester` | 学期 |
| `cq_evaluation` | 一次点评（学生、教师、时间、点评内容、类型） |
| `cq_evaluation_item` | 点评命中的行为条目（每次表扬/待改进一行） |
| `cq_evaluation_photo` | 点评照片 |
| `cq_archive_comment` | 成长档案评语（老师对我说） |
| `cq_audit_log` | 操作日志 |
| `cq_login_log` | 登录日志 |

引擎 InnoDB，字符集 utf8mb4。

---

## 六、初始账号

| 角色 | 账号 | 密码 | 数据范围 |
| --- | --- | --- | --- |
| 超级管理员 | `admin` | `Admin@2026` | 全校 + 系统配置 |
| 学校管理员 | `principal` | `School@2026` | 全校 |
| 年级管理员 | `grade1` | `Grade@2026` | 指定年级 |
| 教师（班主任） | `wangyajing` 等 | `Teach@2026` | 任教班级 |

> 上线前请立即修改这些密码（教师管理页「重置密码」）。种子数据仅供演示，正式使用前可用 `tools/` 里的脚本清空演示数据。

---

## 七、部署到 Linux 服务器

```bash
# 1) 系统依赖（PDF 渲染需要中文字体与 Chromium 运行库）
sudo apt update
sudo apt install -y python3-venv python3-pip nginx \
     fonts-noto-cjk fonts-wqy-zenhei libnss3 libatk1.0-0 libatk-bridge2.0-0 \
     libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 \
     libxrandr2 libgbm1 libasound2

# 2) 代码与虚拟环境
sudo mkdir -p /srv/cq && sudo chown $USER /srv/cq
git clone <repo> /srv/cq
cd /srv/cq
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium     # 首次生成 PDF 需要

# 3) 配置与建表
cp .env.example .env && vi .env
python tools/init_db.py --apply

# 4) systemd
sudo tee /etc/systemd/system/cq.service > /dev/null <<'EOF'
[Unit]
Description=Comprehensive Quality Evaluation
After=network.target

[Service]
User=www-data
WorkingDirectory=/srv/cq
Environment="PATH=/srv/cq/venv/bin"
ExecStart=/srv/cq/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload && sudo systemctl enable --now cq

# 5) Nginx 反向代理（上传体积要放开）
sudo tee /etc/nginx/sites-available/cq > /dev/null <<'EOF'
server {
    listen 80;
    server_name cq.example.com;
    client_max_body_size 20m;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 180s;
    }
}
EOF
sudo ln -s /etc/nginx/sites-available/cq /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### PDF 生成说明
- 使用 Playwright 调用本机 Chrome / Edge / Chromium 渲染，无需额外服务
- 可通过环境变量 `CQ_BROWSER_PATH` 指定浏览器可执行文件路径
- 服务器缺少中文字体会导致 PDF 方框乱码，务必安装 `fonts-noto-cjk`

---

## 八、数据备份

每日 02:00 备份，保留 30 天：

```bash
sudo tee /etc/cron.d/cq-backup > /dev/null <<'EOF'
0 2 * * * root /srv/cq/tools/backup.sh >> /var/log/cq-backup.log 2>&1
EOF
```

`tools/backup.sh` 示例：

```bash
#!/bin/bash
set -e
STAMP=$(date +%F)
DIR=/srv/backup/cq
mkdir -p "$DIR"
mysqldump -h "$MYSQL_HOST" -u "$MYSQL_USER" -p"$MYSQL_PASSWORD" \
  --single-transaction --default-character-set=utf8mb4 \
  "$MYSQL_DATABASE" | gzip > "$DIR/cq_$STAMP.sql.gz"
tar czf "$DIR/uploads_$STAMP.tar.gz" -C /srv/cq/app uploads
find "$DIR" -name '*.gz' -mtime +30 -delete
```

---

## 九、常用脚本

| 脚本 | 用途 |
| --- | --- |
| `tools/db_check.py` | 检查数据库连通性、版本、字符集 |
| `tools/init_db.py` | 建表（`--dry-run` 预览，`--apply` 执行） |
| `tools/create_app_user.py` | 创建最小权限应用账号 |
| `tools/seed.py` | 生成演示数据 |
| `tools/smoke.py` | 页面与权限巡检 |

---

## 十、常见问题

**1. 页面 403**
当前账号的数据范围不包含目标班级/学生。教师只能访问任教班级，年级管理员只能访问本年级。

**2. PDF 中文变方块**
服务器缺中文字体，安装 `fonts-noto-cjk` 后重启服务。

**3. PDF 生成很慢**
首次渲染需启动浏览器进程，约 3–6 秒；批量导出按学生逐个渲染，属正常现象。

**4. 图表在 PDF 中不显示**
PDF 模板内联了 ECharts 源码，并关闭了入场动画、等待 `window.__chartsReady`。若自行修改图表配置，请保留 `animation: false`，否则会出现「只有散点没有连线」的中间帧。

**5. 上传图片失败**
检查 `UPLOAD_DIR` 目录写权限与 `MAX_UPLOAD_MB` 限制，Nginx 侧还需放开 `client_max_body_size`。

---

## 十一、二次开发提示

- 权限判断统一走 `app/core/permissions.py`，路由里用 `assert_class` / `assert_evaluate` / `assert_manage_org`，不要自己写角色判断
- 统计口径统一走 `app/services/stats_service.py`，页面与 PDF 共用同一份数据
- 新增指标只需在「评价指标」页维护，无需改代码
- 修改 PDF 版式请改 `app/pdf_templates/archive.html`，预览地址 `/archives/preview/{student_id}` 可直接看到 A4 效果
