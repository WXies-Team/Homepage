# AGENTS.md — Homepage

WXies 团队组织主页（`www.wxies.cn`）：Astro 7 + Tailwind 4 静态站，无 CMS、无 API。推送 `main` 构建并 rsync `dist/` 到线上；只推 `*.md` 或 `.github/**` 不部署，需 `workflow_dispatch`。

## 命令

| 用途 | 命令 |
| --- | --- |
| 安装依赖 | `npm install`（Node ≥ 22.23.4） |
| 本地开发 | `npm run dev` |
| 预览构建产物 | `npm run preview` |
| 构建与校验 | `npm run build` → `dist/`；CI 检查 = `dist/index.html` 存在 |
| 单个测试与 lint | 无——`npm run build` 是唯一门禁 |

CI 用 `npm install` 而非 `npm ci`；依赖报错先 `npm install` 再判断构建结果。

## 领域规则

- 词标源 `design/logo.svg`；`design/logo.ai` 是 CorelDRAW 导出，e/a 内孔已丢，不要再解析。
- `public/icons/icon.svg` 由设计脚本生成，位图由 `build.mjs` 写入；根目录图标与 `public/` 静态资源原样复制，`src/assets/` 才打包带哈希。
- 新页面放 `src/pages/<name>.astro` 并从 Navbar 与 Footer 链入；布局在 `src/layouts/Layout.astro`，组件在 `src/components/`，样式在 `src/styles/global.css`。
- 站点规范 URL 在 `astro.config.mjs` 的 `site`。

## 边界

### 始终

- 改 `src/` 或配置后先跑 `npm run build` 再推送。
- 改布局或组件后检查桌面与移动端。

### 先问

- 加依赖（集合刻意最小：astro + tailwind）、改 `astro.config.mjs` 或重设字体与配色。
- 改 `.github/workflows/deploy.yml` 或构建输出目录（workflow 从固定路径 rsync `dist/`）。

### 禁止

- 提交 `dist/`、`.astro/`、`node_modules/`；只改 `src/`。
- 构建时往站点根写额外文件——rsync 会删掉构建没产出的东西。
- 动面板管理的文件（`.user.ini`、`.htaccess`、`.well-known/`）——它们被 rsync 排除。

## 完成标准

- `npm run build` 退出 0，`dist/index.html` 存在。
- 新页面已从 Navbar 与 Footer 链接。
- 布局或组件改动检查过桌面与移动端。
