// Hình học thuần (không DOM) cho overlay. Tọa độ polygon của server nằm trong hệ pixel của ảnh đã gửi
// (image_width × image_height); SVG viewBox dùng đúng hệ này nên không cần tự đổi tỷ lệ khi vẽ.

// Thu nhỏ để cạnh dài <= maxSide (không phóng to). maxSide null/0/Infinity = giữ nguyên.
export function fitWithin(w, h, maxSide) {
  if (!maxSide || !Number.isFinite(maxSide)) return { w, h, scale: 1 }
  const scale = Math.min(1, maxSide / Math.max(w, h))
  return { w: Math.round(w * scale), h: Math.round(h * scale), scale }
}

export function polygonBBox(points) {
  const xs = points.map((p) => p[0])
  const ys = points.map((p) => p[1])
  return { x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) }
}

// Cỡ chữ nhãn theo đơn vị ảnh, để chữ hiển thị cỡ ~20–28 px khi ảnh vừa khung ~960 px.
export function fontSizeFor(imageW) {
  return Math.max(14, Math.round(imageW / 40))
}

// Vị trí nhãn: ngay trên mép trên khung; sát mép trên ảnh thì đặt bên dưới; không tràn mép phải/trái.
export function labelPosition(points, imageW, imageH, fontSize, textLength) {
  const b = polygonBBox(points)
  const estWidth = textLength * fontSize
  const x = Math.max(0, Math.min(b.x0, imageW - estWidth))
  const above = b.y0 - fontSize * 0.4
  const y = above - fontSize >= 0 ? above : Math.min(imageH - fontSize * 0.3, b.y1 + fontSize * 1.1)
  return { x, y }
}

// Kích thước ảnh mà polygon tham chiếu tới: ưu tiên giá trị server báo; thiếu thì dùng kích thước ảnh đã gửi
// và đánh dấu `assumed` (server cũ chưa trả image_width/height).
export function referenceSize(data, frame) {
  const w = Number(data?.image_width)
  const h = Number(data?.image_height)
  if (w > 0 && h > 0) {
    const aspectMismatch = Math.abs(w / h - frame.w / frame.h) > 0.01
    return { w, h, assumed: false, aspectMismatch }
  }
  return { w: frame.w, h: frame.h, assumed: true, aspectMismatch: false }
}
