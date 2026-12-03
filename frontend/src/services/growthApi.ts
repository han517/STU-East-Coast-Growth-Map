import type { GrowthApi, RequestOptions } from '../types/growth'
import { isSnapshot, isTimeline, object } from './apiValidation'

export class ApiError extends Error {
  constructor(public readonly code: string, message: string, public readonly status: number | null = null) {
    super(message)
    this.name = 'ApiError'
  }
}

export function createGrowthApi({ fetcher = globalThis.fetch.bind(globalThis), timeoutMs = 12000 }: { fetcher?: typeof fetch; timeoutMs?: number } = {}): GrowthApi {
  async function get<T>(path: string, check: (value: unknown) => value is T, options: RequestOptions = {}): Promise<T> {
    const controller = new AbortController()
    const cancel = () => controller.abort()
    options.signal?.addEventListener('abort', cancel, { once: true })
    if (options.signal?.aborted) cancel()
    let timedOut = false
    const timer = setTimeout(() => { timedOut = true; cancel() }, timeoutMs)
    try {
      const response = await fetcher(path, { signal: controller.signal, headers: { Accept: 'application/json' } })
      let body: unknown
      try { body = await response.json() } catch {
        if (!response.ok) throw new ApiError('HTTP_ERROR', `服务暂不可用（HTTP ${response.status}），请稍后重试。`, response.status)
        throw new ApiError('INVALID_RESPONSE', '服务返回的数据无法读取，请重试。')
      }
      if (!response.ok) {
        if (object(body) && object(body.error) && typeof body.error.code === 'string' && typeof body.error.message === 'string') {
          throw new ApiError(body.error.code, body.error.message, response.status)
        }
        throw new ApiError('HTTP_ERROR', `服务暂不可用（HTTP ${response.status}），请稍后重试。`, response.status)
      }
      if (!check(body)) throw new ApiError('INVALID_RESPONSE', '服务返回的数据不符合接口约定，请重试。')
      return body
    } catch (error) {
      if (options.signal?.aborted) throw new DOMException('请求已取消', 'AbortError')
      if (timedOut) throw new ApiError('TIMEOUT', '请求超时，请检查后端服务后重试。')
      if (error instanceof ApiError) throw error
      throw new ApiError('NETWORK_ERROR', '无法连接校园资料服务，请确认后端已启动后重试。')
    } finally {
      clearTimeout(timer)
      options.signal?.removeEventListener('abort', cancel)
    }
  }
  return {
    getTimeline: options => get('/api/v1/timeline', isTimeline, options),
    getMapSnapshot: (year, options) => get(`/api/v1/map?year=${encodeURIComponent(year)}`, isSnapshot, options),
  }
}
