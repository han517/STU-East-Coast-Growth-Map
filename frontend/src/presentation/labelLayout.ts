/** 只调整屏幕文字位置；几何、资料坐标和建筑状态均由输入提供。 */
interface LabelBox { id: string; x: number; y: number; width: number; height: number }
interface Viewport { width: number; height: number }

export function layoutLabels(labels: LabelBox[], viewport: Viewport): LabelBox[] {
  const offsets: [number, number][] = []
  for (let row = -4; row <= 4; row++) {
    for (let col = -4; col <= 4; col++) offsets.push([col, row])
  }
  offsets.sort((a, b) => a[0] ** 2 + a[1] ** 2 - b[0] ** 2 - b[1] ** 2)
  const placed: LabelBox[] = []
  for (const label of labels) {
    const candidates = offsets.map(([col, row]) => ({ ...label, x: label.x + col * (label.width + 8), y: label.y + row * (label.height + 8) }))
    const free = candidates.find(candidate => {
      const inside = candidate.x - candidate.width / 2 >= 4 && candidate.x + candidate.width / 2 <= viewport.width - 4 &&
        candidate.y - candidate.height / 2 >= 4 && candidate.y + candidate.height / 2 <= viewport.height - 4
      return inside && placed.every(other => Math.abs(candidate.x - other.x) >= (candidate.width + other.width) / 2 + 3 || Math.abs(candidate.y - other.y) >= (candidate.height + other.height) / 2 + 3)
    })
    placed.push(free ?? { ...label })
  }
  return placed
}
