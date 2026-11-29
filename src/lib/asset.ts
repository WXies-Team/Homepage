import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'

const cache = new Map<string, string>()

/**
 * 静态资源 URL：带内容哈希（md5 前 8 位），与 PHP 侧同一套写法。
 * 只管 public/ 下不会被构建改名的资源（图标、分享图）；CSS/JS 由 Astro 输出带哈希的文件名。
 */
export function asset(path: string): string {
  let v = cache.get(path)
  if (!v) {
    try {
      v = createHash('md5').update(readFileSync(`public${path}`)).digest('hex').slice(0, 8)
    } catch {
      v = '0'
    }
    cache.set(path, v)
  }
  return `${path}?v=${v}`
}
