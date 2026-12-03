/**
 * 时间轴使用连续年份值（小数部分表示年内进度），展示时换算为「年/月」。
 * 展示只写数字，不附加「年」「月」等单位字样。
 */
export function yearMonthLabel(year: number | null | undefined): string {
  if (year === null || year === undefined || !Number.isFinite(year)) return ''
  const whole = Math.floor(year)
  // 先消除浮点噪声再取整月，避免 2024+1/12 之类的边界被算成上一个月。
  const elapsed = Math.round((year - whole) * 12 * 1e6) / 1e6
  const month = Math.min(12, Math.max(1, Math.floor(elapsed) + 1))
  return `${whole}/${month}`
}
