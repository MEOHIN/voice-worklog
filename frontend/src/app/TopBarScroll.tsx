"use client";

// 내리면 위쪽 묶음(.topbar: 상단바 + 화면 머리)이 함께 밀려 올라가고, 살짝 올리면 한 번에 내려온다.
import { useEffect } from "react";

const REVEAL_PX = 8; // 이만큼 올리면 보인다. 손떨림에는 반응하지 않는다

export function TopBarScroll() {
  useEffect(() => {
    const root = document.documentElement;
    let last = window.scrollY;
    let hidden = 0; // 지금 위로 밀어 올린 만큼(px)

    const onScroll = () => {
      const y = Math.max(0, window.scrollY);
      const height = [...document.querySelectorAll<HTMLElement>(".topbar")].reduce(
        (sum, el) => sum + el.offsetHeight,
        0,
      );
      // 끌어서 옮기는 동안에는 놓을 자리를 가리지 않게 올려 둔다
      const dragging = document.querySelector("[data-dragging]") !== null;
      const up = y < last;
      if (dragging) hidden = Math.min(height, y);
      else if (y > last) hidden = Math.min(height, hidden + y - last);
      else if (last - y >= REVEAL_PX || y === 0) hidden = 0;
      else return; // 조금씩 올린 만큼을 모아서 본다
      last = y;
      root.style.setProperty("--topbar-ms", up && !dragging ? "200ms" : "0ms");
      root.style.setProperty("--topbar-y", `${-hidden}px`);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  return null;
}
