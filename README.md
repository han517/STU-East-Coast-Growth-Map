# 汕头大学东海岸校区生长地图

本项目有两个浏览器入口。生长地图用时间轴展示 2019—2026 年间的建筑变化，校园漫游在时间轴末年的地图上提供键盘探索。两个入口共用同一套 FastAPI 服务、SQLite 数据和地图快照接口。2026 年快照沿用最近已知状态。

## 环境与技术栈

- 后端使用 Python 3.11 或更新版本、FastAPI、Pydantic、Uvicorn 和 Python 自带的 SQLite。依赖及版本见 `backend/requirements.txt`。
- 前端使用 Vue 3、TypeScript、Vite 和 Leaflet。建议使用 Node.js 24 与自带的 npm，其他兼容版本见 `frontend/package.json`。用 `npm ci` 按 `frontend/package-lock.json` 安装。
- 本次验收使用 Windows、Python 3.12.5、Node.js 24.16.0 和 npm 11.13.0。
- 底图使用 `CRS.Simple` 局部坐标。建筑范围为示意轮廓，来源及数据保存在 `data/research/` 和 `resources/maps/`。底图、头像、音乐和地点配音均随项目提供。

## 本地启动

以下是 Windows PowerShell 命令，均从项目根目录执行。首次打开源码包时，安装依赖并初始化数据。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe backend\scripts\init_data.py
npm.cmd --prefix frontend ci
```

数据初始化从 `data/research/` 与 `resources/maps/` 读取源数据，生成 `data/campus.sqlite3`。初始化成功后会输出建筑、来源、事件和几何条目数量。源数据更新后，可在关闭服务后重新执行初始化命令。

在一个终端启动后端。

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

在另一个终端启动前端。

```powershell
npm.cmd --prefix frontend run dev
```

- 生长地图打开 [127.0.0.1:5173](http://127.0.0.1:5173/)。首次进入显示空底图。拖动时间轴，建筑轮廓和名称会随时间出现。滑到末年后可点击「进入校园漫游」。
- **背景音乐自动播放** 浏览器允许自动播放时，首次打开或刷新生长地图会自动播放背景音乐。建议在浏览器设置中搜索「媒体自动播放」，将项目站点（本地为 `http://127.0.0.1:5173`）设为「允许」，再刷新页面。如果浏览器仍拦截，点击页面右上角的音乐开关即可手动播放。 [Microsoft Edge 媒体自动播放设置](https://www.microsoft.com/en-us/edge/learning-center/manage-autoplay)
- 漫游也可直接打开 [127.0.0.1:5173/walk.html](http://127.0.0.1:5173/walk.html)。按住 `W`、`S`、`A`、`D` 上下左右移动，松键停止，失焦回到本次出生点。走入建筑范围会出现气泡并播放台词，离开再进入可重播。点击「返回生长地图」会回到时间轴末年。
- 前端通过 Vite 将 `/api` 请求转发至 `127.0.0.1:8000`。如果调整后端端口，请同步修改 `frontend/vite.config.ts` 中的代理目标。
- 结束运行时，在前端和后端各自的终端按 `Ctrl+C`。开发服务与构建预览都使用 `5173`，切换模式前请先停止当前前端服务。

在 macOS 或 Linux 上可用 `python3 -m venv .venv` 创建环境。将命令中的 `.\.venv\Scripts\python.exe` 换成 `./.venv/bin/python`，将 `npm.cmd` 换成 `npm`，并使用 `/` 作为路径分隔符。

## 构建与部署

```powershell
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
```

构建产物位于 `frontend/dist/`，内含 `index.html`、`walk.html` 和资源。要在本机预览产物，请保持后端运行，停止开发前端，再执行 `npm.cmd --prefix frontend run preview`。两个页面地址与开发模式相同。

部署时，在服务器上按上述步骤安装后端依赖并初始化 SQLite，再运行 Uvicorn。用静态文件服务器托管 `frontend/dist/`，并在同一域名下把 `/api/` 反向代理至 FastAPI。请求路径应保留 `/api/`，底图也通过该路径加载。下面是放在 Nginx `server` 配置中的示例。

```nginx
root /path/to/project/frontend/dist;
index index.html;

location / {
    try_files $uri $uri/ =404;
}

location /api/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
}
```

后端部署目录需能读取 `data/` 和 `resources/maps/`。SQLite 由初始化脚本生成，网站运行期间由后端读取。部署后的两个公开页面路径为 `/` 和 `/walk.html`。

## 项目结构与验证

- `backend/app/` 提供数据模型、SQLite 读取、年份状态计算和 API。`backend/scripts/init_data.py` 负责数据初始化。
- `frontend/src/views/` 包含生长地图和校园漫游。共用 ViewModel 在 `frontend/src/stores/`，接口访问在 `frontend/src/services/`，角色移动和地点触发在 `frontend/src/presentation/`。
- `data/research/` 保存原始建筑记录及来源。`resources/maps/` 保存底图、坐标配置及 GeoJSON 轮廓。

服务运行时，可从后端的 [交互式 API 文档](http://127.0.0.1:8000/docs) 检查接口，机器可读契约位于 `/openapi.json`。以下命令通过前端代理检查服务、年份与末年建筑数量。

```powershell
Invoke-RestMethod http://127.0.0.1:5173/api/v1/health
(Invoke-RestMethod http://127.0.0.1:5173/api/v1/timeline).year
(Invoke-RestMethod 'http://127.0.0.1:5173/api/v1/map?year=2026').buildings.Count
```

预期健康状态为 `ok`，时间点为 2019—2026，末年快照含 10 项。随源码可继续运行类型检查、构建和上述接口检查。
