# 我的信息看板

一个很小的静态信息看板：

- `fetch_data.py` 定时抓取公开 JSON 数据，生成 `docs/data/latest.json`
- `docs/` 是纯静态页面，不需要前端框架
- GitHub Actions 每小时自动运行一次脚本并把变化提交回仓库
- GitHub Pages 直接发布 `docs/`，无需额外的部署工作流

## 数据来源

数据取自 [Info Grabber](https://pl99y.github.io/infograb/) 的公开数据文件：

- `data/news_timeline_latest.json`（新闻流）
- `data/news_hotsearch_latest.json`（热搜）

该站点是 JavaScript 渲染的静态页面，直接抓 HTML 只能拿到空框架，所以这里请求的是它实际
使用的数据文件。项目只取这两个板块，页面上注明来源。若打算长期公开运行，建议先和朋友
打个招呼，或之后把数据源换成自己的公开来源。

## 目录结构

```text
fetch_data.py                      抓取并整理数据
requirements.txt                   Python 依赖
docs/index.html                    静态页面
docs/style.css                     页面样式
docs/app.js                        页面逻辑
docs/data/latest.json              生成的数据（会被 Actions 更新）
.github/workflows/update.yml       定时任务
```

## 本地运行

环境：Python 3.11（当前机器已有）。

```powershell
py -m pip install -r requirements.txt
py fetch_data.py
py -m http.server 8000 --directory docs
```

然后打开 <http://localhost:8000/> 查看页面。

不要直接双击 `docs/index.html`，浏览器会拦截 `file://` 页面读取本地 JSON 的请求。

## 首次发布到 GitHub

1. 在 GitHub 新建一个公开仓库，例如 `my-infograb`。**不要**勾选创建 README、
   `.gitignore` 或 License，让仓库保持完全空白。
2. 在本目录执行：

   ```powershell
   git init -b main
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/<你的用户名>/my-infograb.git
   git push -u origin main
   ```

3. 打开仓库的 `Settings → Pages`：
   - `Build and deployment → Source` 选择 `Deploy from a branch`
   - `Branch` 选择 `main`，目录选择 `/docs`，保存
4. 打开仓库的 `Settings → Actions → General → Workflow permissions`，确认允许
   `Read and write permissions`（如果 Actions 提交失败，通常就是这里权限不够）。
5. 打开仓库的 `Actions` 页，选择 `Update info data`，点击 `Run workflow` 手动运行一次。
6. 等 Actions 完成、Pages 部署完成后访问：

   ```text
   https://<你的用户名>.github.io/my-infograb/
   ```

## 定时更新说明

- 当前 cron 为 `23 * * * *`，即每小时第 23 分钟运行；GitHub Actions 的定时任务使用 UTC。
- Actions 会先运行脚本，再只提交 `docs/data/latest.json` 的变化；内容没变时不产生提交。
- 脚本只在内容确实变化时重写 JSON，`generated_at` 表示最后一次有内容变化的抓取时间。
- GitHub Actions 的定时任务可能有几分钟延迟；修改 cron 后需要等下一次调度或手动触发。

## 本地验证

```powershell
py fetch_data.py
py -c "import json; d=json.load(open('docs/data/latest.json', encoding='utf-8')); print(d['generated_at'], len(d['news']['items']), len(d['hotsearch']['items']))"
```

脚本在数据源无法访问或返回格式异常时会退出非零，并不会覆盖旧的
`docs/data/latest.json`。

## 以后想加板块

1. 在 `fetch_data.py` 中新增一个抓取函数和归一化函数，把结果加入输出 JSON。
2. 在 `docs/app.js` 中增加对应的 tab 或列表渲染逻辑。
3. 在 `docs/index.html` 中增加 tab 按钮。
4. 如果来源不是 JSON，可以在依赖里加入 `beautifulsoup4`，用来解析 HTML。

## 注意事项

- 只抓取公开、无需登录的内容；不要加入登录态 Cookie 或绕过访问控制。
- 保持低频请求，当前每次运行只请求两个 JSON 文件，并使用说明用途的 User-Agent。
- 页面只展示标题和原始链接，并注明来源；如果要公开大量转载内容，需要自行确认版权和来源站规则。
- 本项目依赖朋友的站点结构；如果上游字段改名，需要同步修改 `fetch_data.py` 中的字段映射。
