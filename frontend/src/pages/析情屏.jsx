import React, { useEffect, useState } from "react";
import { api } from "../api.js";

const 池键 = "问询池-甲";

export default function 析情屏() {
  const [g, setG] = useState(null);
  const [容, set容] = useState(null);
  const [错, set错] = useState("");
  // 挂徽与容量仪表同刷
  const 刷 = () =>
    Promise.all([
      api("/api/情概况"),
      api(`/api/池容量?池键=${encodeURIComponent(池键)}`),
    ])
      .then(([x, y]) => { setG(x); set容(y); })
      .catch((e) => set错(e.message));
  useEffect(() => { 刷(); }, []);
  const 跑 = async (path) => {
    set错("");
    try {
      await api(path, { method: "POST", body: JSON.stringify({ 池键 }) });
      await 刷();
    } catch (e) { set错(e.message); }
  };
  return (
    <div className="卡">
      <p className="英雄">析钉</p>
      <p className="副">查询入池，正负缓存落格，寿期扫废，权威回填对拍。</p>
      <div className="行">
        <button className="珀" onClick={() => 跑("/api/清场归零")}>清场归零</button>
        <button onClick={() => 跑("/api/灌一撮问询")}>灌一撮问询</button>
        <button className="次" onClick={刷}>刷新</button>
      </div>
      {错 && <div className="错">{错}</div>}
      {g && (
        <ul className="徽">
          <li><b>{g.问询}</b><span>问询</span></li>
          <li><b>{g.正活}</b><span>正格活</span></li>
          <li><b>{g.负活}</b><span>负格活</span></li>
          <li><b>{g.命中}</b><span>命中账</span></li>
          <li><b>{g.权威开}</b><span>权威开</span></li>
          <li><b>{g.空桩}</b><span>空桩</span></li>
          {容 && <li><b>{容.上限}</b><span>池容上限</span></li>}
          {容 && <li><b>{容.已用}</b><span>池容已用</span></li>}
        </ul>
      )}
    </div>
  );
}
