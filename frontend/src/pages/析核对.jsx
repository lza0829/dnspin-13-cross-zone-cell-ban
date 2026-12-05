import React, { useEffect, useState } from "react";
import { api } from "../api.js";

export default function 析核对() {
  const [k, setK] = useState(null);
  const [点, set点] = useState(null);
  const [错, set错] = useState("");
  const 刷 = () => api("/api/析核对").then(setK).catch((e) => set错(e.message));
  const 点验 = () => api("/api/点验").then(set点).catch((e) => set错(e.message));
  useEffect(() => { 刷(); 点验(); }, []);
  const 半截 = async () => {
    set错("");
    try {
      await api("/api/半截回填", { method: "POST", body: "{}" });
      await 刷();
    } catch (e) { set错(e.message); }
  };
  return (
    <div className="卡">
      <h2>析核对</h2>
      <div className="行">
        <button className="珀" onClick={() => { 刷(); 点验(); }}>再核一次</button>
        <button className="次" onClick={半截}>半截回填</button>
      </div>
      {错 && <div className="错">{错}</div>}
      {k && (
        <ul className="徽">
          <li><b>{k.核对位}</b><span>核对位</span></li>
          <li><b>{k.本区号?.join(" / ")}</b><span>本区号</span></li>
          <li><b>{k.外区号?.length ? k.外区号.join(" / ") : "无"}</b><span>外区号</span></li>
          <li><b>{String(k.禁证有无)}</b><span>禁证有无（{k.禁证数}）</span></li>
          <li><b>{String(k.甲格存活)}</b><span>甲格存活</span></li>
          <li><b>{String(k.乙格存活)}</b><span>乙格存活</span></li>
          <li><b>{String(k.命中区齐)}</b><span>命中不串区</span></li>
          <li><b>{String(k.半截脏)}</b><span>半截脏</span></li>
        </ul>
      )}
      {点 && (
        <div className="点验">
          <h3>点验</h3>
          <table>
            <thead>
              <tr><th>步</th><th>入口</th><th>结果</th><th>错码</th></tr>
            </thead>
            <tbody>
              {点.步.map((s, i) => (
                <tr key={i}>
                  <td>{s.步}</td>
                  <td>{s.入口区号 || s.证号 || "—"}</td>
                  <td className={s.结果 === "红" || s.结果 === "拒" ? "危" : "好"}>{String(s.结果)}</td>
                  <td><code>{s.错码 || "—"}</code></td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="串禁">串禁号：{点.串禁号?.length ? 点.串禁号.join(" · ") : "无"}</p>
          <p className="串禁">串禁样张：{(点.串禁样张 || []).length ? `甲区→乙区 ${点.串禁样张.length} 张` : "无"}</p>
          <p className="串禁">串格水位：{点.串格水位}</p>
        </div>
      )}
    </div>
  );
}
