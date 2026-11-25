import { useRef, useState } from "react";

const MAX_SIDE = 1280; // thu nhỏ cạnh dài tối đa trước khi gửi

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = URL.createObjectURL(file);
  });
}

// Thu nhỏ ảnh; tọa độ khung server trả về sẽ tính theo ảnh đã thu nhỏ này
async function shrink(file) {
  const img = await loadImage(file);
  const s = Math.min(1, MAX_SIDE / Math.max(img.naturalWidth, img.naturalHeight));
  const w = Math.round(img.naturalWidth * s);
  const h = Math.round(img.naturalHeight * s);
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  c.getContext("2d").drawImage(img, 0, 0, w, h);
  const blob = await new Promise((res) => c.toBlob(res, "image/jpeg", 0.9));
  return { blob, canvas: c, w, h };
}

export default function App() {
  const [apiUrl, setApiUrl] = useState("");
  const [huong, setHuong] = useState("phai_sang_trai");
  const [small, setSmall] = useState(null); // ảnh đã thu nhỏ
  const [data, setData] = useState(null);
  const [e2e, setE2e] = useState(null);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState("");
  const canvasRef = useRef(null);

  const base = () => apiUrl.trim().replace(/\/$/, "");

  function draw(src, boxes) {
    const c = canvasRef.current;
    const k = Math.min(1, 800 / src.width); // vừa màn hình
    c.width = src.width * k;
    c.height = src.height * k;
    const ctx = c.getContext("2d");
    ctx.drawImage(src, 0, 0, c.width, c.height);
    ctx.lineWidth = 2;
    ctx.font = '18px "PingFang SC","Songti SC","Noto Serif CJK SC",serif';

    boxes.forEach((b, i) => {
      ctx.strokeStyle = "#e11d48";
      ctx.beginPath();
      b.points.forEach(([x, y], j) =>
        j ? ctx.lineTo(x * k, y * k) : ctx.moveTo(x * k, y * k)
      );
      ctx.closePath();
      ctx.stroke();

      const [x0, y0] = b.points[0];
      const label = `${i + 1}. ${b.doc_text}${b.phien_am ? " – " + b.phien_am : ""}`;
      const w = ctx.measureText(label).width + 8;
      let ty = y0 * k - 24;
      if (ty < 0) ty = y0 * k + 4; // sát mép trên thì đặt nhãn bên dưới
      ctx.fillStyle = "rgba(0,0,0,0.75)";
      ctx.fillRect(x0 * k, ty, w, 22);
      ctx.fillStyle = "#fff";
      ctx.fillText(label, x0 * k + 4, ty + 17);
    });
  }

  async function onPick(e) {
    const f = e.target.files[0];
    if (!f) return;
    setData(null);
    setE2e(null);
    setMsg("");
    const s = await shrink(f);
    setSmall(s);
    draw(s.canvas, []);
  }

  async function checkHealth() {
    setMsg("Đang kiểm tra...");
    try {
      const r = await fetch(`${base()}/health`);
      const d = await r.json();
      setMsg(d.ok ? "✅ Server sống" : "Server trả lời lạ: " + JSON.stringify(d));
    } catch {
      setMsg("❌ Không gọi được server. Kiểm tra URL tunnel (có thể đã đổi).");
    }
  }

  async function run() {
    if (!small || !apiUrl) {
      setMsg("Cần nhập URL server và chọn ảnh");
      return;
    }
    setLoading(true);
    setMsg("Đang xử lý (có thể mất ~10 giây trên CPU)...");
    try {
      const fd = new FormData();
      fd.append("file", small.blob, "anh.jpg");
      const t0 = performance.now();
      const r = await fetch(`${base()}/ocr?huong=${huong}`, {
        method: "POST",
        body: fd,
      });
      if (!r.ok) throw new Error(`Server trả mã ${r.status}`);
      const d = await r.json();
      setE2e(Math.round(performance.now() - t0));
      setData(d);
      draw(small.canvas, d.boxes);
      setMsg("");
    } catch (err) {
      setMsg("❌ " + String(err));
    }
    setLoading(false);
  }

  return (
    <div style={{ maxWidth: 860, margin: "0 auto", padding: 16, fontFamily: "sans-serif" }}>
      <h2>AR Hán–Nôm (demo ảnh)</h2>

      <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
        <input
          style={{ flex: 1 }}
          placeholder="URL server, ví dụ https://xxxx.trycloudflare.com"
          value={apiUrl}
          onChange={(e) => setApiUrl(e.target.value)}
        />
        <button onClick={checkHealth}>Kiểm tra server</button>
      </div>

      <div style={{ display: "flex", gap: 8, marginBottom: 8, flexWrap: "wrap" }}>
        <input type="file" accept="image/*" onChange={onPick} />
        <select value={huong} onChange={(e) => setHuong(e.target.value)}>
          <option value="phai_sang_trai">Đọc phải → trái (hoành phi)</option>
          <option value="trai_sang_phai">Đọc trái → phải</option>
        </select>
        <button onClick={run} disabled={loading}>
          {loading ? "Đang xử lý..." : "Nhận dạng"}
        </button>
      </div>

      {msg && <p>{msg}</p>}
      <canvas ref={canvasRef} style={{ maxWidth: "100%", border: "1px solid #ccc" }} />

      {data && (
        <div style={{ marginTop: 12 }}>
          <p>
            <b>Văn bản:</b> {data.text}
            <br />
            <b>Model trên server:</b> {data.latency_ms} ms ·{" "}
            <b>Tổng (bấm → ra):</b> {e2e} ms
            <br />
            <b>Ảnh gửi đi:</b> {small.w}×{small.h} px,{" "}
            {Math.round(small.blob.size / 1024)} KB
          </p>
          <ol>
            {data.boxes.map((b, i) => (
              <li key={i}>
                {b.doc_text} · tin cậy {b.score.toFixed(2)}
                {b.phien_am ? " · " + b.phien_am : ""}
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}