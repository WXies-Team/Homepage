# AGENTS.md — Homepage

WXies 团队组织主页（`www.wxies.cn`）：Astro 7 + Tailwind 4 静态站，无 CMS、无 API。推送 `main` 构建并 rsync `dist/`；只推 `*.md` 或 `.github/**` 不部署，需 `workflow_dispatch`。

## 命令

- 安装依赖：`npm install`（Node ≥ 22.23.4；缺依赖时可 `npm ci --prefer-offline --no-audit --no-fund --no-update-notifier`）
- 本地开发：`npm run dev`；预览构建产物：`npm run preview`
- 本地最小构建验证（编写代码时只跑它）：`npm run build` → `dist/`，并确认 `dist/index.html` 存在；无独立测试/lint
- 完整构建/部署必须交给 GitHub Actions：`.github/workflows/deploy.yml` 负责 `npm ci`、构建、产物校验与 rsync 部署；本地不执行部署或重复 CI 的完整流程，需要部署/完整验证时推送或手动触发 workflow。

## 硬约束

- 词标源 `design/logo.svg`；`design/logo.ai` 内孔已丢，不要解析。
- `public/icons/icon.svg` 由设计脚本生成，位图由 `build.mjs` 写入；根目录图标与 `public/` 静态资源原样复制，`src/assets/` 才打包带哈希。
- 新页面放 `src/pages/<name>.astro` 并从 Navbar 与 Footer 链入；布局 `src/layouts/Layout.astro`，组件 `src/components/`，样式 `src/styles/global.css`，规范 URL 在 `astro.config.mjs` 的 `site`。
- 禁止：提交 `dist/`、`.astro/`、`node_modules/`（只改 `src/`）；构建时往站点根写额外文件（rsync 会删构建未产出的文件）；动面板管理的文件（`.user.ini`、`.htaccess`、`.well-known/`，被 rsync 排除）。
- 先问：加依赖（集合刻意最小：astro + tailwind）、改 `astro.config.mjs` 或重设字体与配色、改 `.github/workflows/deploy.yml` 或构建输出目录。

## 验证

- 编写代码时本地只跑最小 build 验证：`npm run build` 退出 0 且 `dist/index.html` 存在；新页面已从 Navbar 与 Footer 链接；布局/组件改动检查桌面与移动端。未运行的检查注明。
- 完整构建/部署由 `.github/workflows/deploy.yml` 在 GitHub Actions 执行；本地不执行部署或完整 CI 打包流程。
