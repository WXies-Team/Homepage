# AGENTS.md — Homepage

WXies 团队组织主页，`www.wxies.cn`：Astro 7 + Tailwind 4 静态站，无 CMS、无 API。推送 `main` 构建并 rsync `dist/` 到线上站点根目录；只推 `*.md` 或 `.github/**` 不部署，需要 `workflow_dispatch`。

## 命令

| 用途 | 命令 |
| --- | --- |
| 安装依赖 | `npm install`（Node ≥ 22.23.4，Astro 7 下限，同时写在 `engines`） |
| 本地开发 | `npm run dev` |
| 预览构建产物 | `npm run preview` |
| 构建与校验 | `npm run build` → `dist/`；CI 检查 = `dist/index.html` 存在 |
| 单个测试与 lint | 无——`npm run build` 是唯一门禁 |

CI 用 `npm install`（不是 `npm ci`）；依赖报错先 `npm install`，再判断构建结果。

## 领域规则

- 词标源 `design/logo.svg`；`design/logo.ai` 是 CorelDRAW 导出，e/a 的内孔已丢，不要再解析它。
- `python3 compose-icons.py`（在 EPassport 仓）出 `public/icons/icon.svg`，位图由 `build.mjs` 写入；规则见 `~/.config/opencode/docs/icons.md`。

## 按需阅读

| 任务 | 读什么 |
| --- | --- |
| 站点规范 URL | `astro.config.mjs`（`site`） |
| 部署语义与排除 | `ci/deploy-managed.sh`、`ci/deploy-exclude.txt`、`~/.config/opencode/docs/deploy.md` |
| 静态资源 | `public/`（原样复制）、`src/assets/`（打包并带哈希） |
| 布局与组件 | `src/layouts/Layout.astro`、`src/components/`、`src/styles/global.css` |
| 提交格式 | `~/.config/opencode/docs/committing.md` |
| 全局规则 | `~/.config/opencode/AGENTS.md` |

## 边界

### 始终

- 改 `src/` 或配置后先跑 `npm run build` 再推送。
- 新页面放 `src/pages/<name>.astro`，并从 Navbar 与 Footer 链入。
- 改布局或组件后检查桌面与移动端。

### 先问

- 加依赖（集合刻意最小：astro + tailwind）、改 `astro.config.mjs`（site URL 或输出），或重设 `src/styles/global.css` 的字体与配色。
- 改 `.github/workflows/deploy.yml` 或构建输出目录（workflow 从固定路径 rsync `dist/`）。

### 禁止

- 提交 `dist/`、`.astro/`、`node_modules/`（都在 gitignore 里）；只改 `src/`。
- 构建时往站点根写额外文件——部署 rsync 会删掉构建没有产出的东西。
- 动面板管理的文件（`.user.ini`、`.htaccess`、`.well-known/`）——它们被 rsync 排除，留在服务器上。

## 完成标准

- `npm run build` 退出 0，`dist/index.html` 存在。
- 新页面已从 Navbar 与 Footer 链接。
- 布局或组件改动检查过桌面与移动端。
