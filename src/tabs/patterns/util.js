export const put = (node, ...kids) => node.replaceChildren(...kids.flat(Infinity).filter(k => k != null && k !== false && k !== ''));
export const pct = x => `${Math.round(x * 100)}%`;
export const css = `
.pt-pick { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr)); gap: 8px; }
.pt-pick > div { border: 1px solid var(--line); border-top: 5px solid var(--c); border-radius: 4px; padding: 8px 10px; }
.pt-pick > div.on { border-color: var(--ink); border-top-color: var(--c); }
.pt-pick button.name { border: 0; padding: 6px 0; font-weight: 600; text-align: left; min-height: 36px; }
.pt-bar { display: flex; gap: 2px; height: 22px; min-width: 0; } .pt-bar span { font-size: 12px; line-height: 22px; text-align: center; overflow: hidden; white-space: nowrap; }
.pt-bar.thin { opacity: .45; } .pt-bar span:first-child { border-radius: 4px 0 0 4px; } .pt-bar span:last-child { border-radius: 0 4px 4px 0; }
.pt-row { display: grid; grid-template-columns: minmax(96px, 190px) 1fr; gap: 8px; align-items: center; margin: 3px 0; font-size: 14px; }
.pt-row > button { text-align: left; padding: 4px 6px; border-color: transparent; overflow-wrap: anywhere; } .pt-row > button[aria-pressed=true] { border-color: var(--ink); }
.pt-key { display: inline-block; width: 11px; height: 11px; border-radius: 2px; margin-right: 5px; }
.pt-legend { display: flex; flex-wrap: wrap; gap: 2px 14px; font-size: 13px; }
.pt-wide { overflow-x: auto; } .pt-wide table { border-collapse: collapse; font-size: 13px; } .pt-wide th, .pt-wide td { padding: 4px 8px; text-align: right; border-bottom: 1px solid var(--line); font-weight: 400; } .pt-wide th:first-child { text-align: left; }
.pt-passages li { margin: 0 0 10px; max-width: 75ch; }
.ax-map { position: relative; height: clamp(300px, 52vh, 600px); border: 1px solid var(--line); border-radius: 4px; } .ax-map canvas { width: 100%; height: 100%; display: block; touch-action: pan-y; }
.ax-tests { display: grid; gap: 2px; } .ax-test { display: grid; grid-template-columns: minmax(120px, 260px) 1fr 44px; gap: 8px; align-items: center; font-size: 14px; min-height: 28px; }
.ax-line { position: relative; height: 20px; background: linear-gradient(var(--axis), var(--axis)) 50% 0 / 1px 100% no-repeat; } .ax-line i { position: absolute; top: 5px; height: 10px; background: var(--line); border-radius: 2px; } .ax-line b { position: absolute; top: 4px; width: 12px; height: 12px; margin-left: -6px; border-radius: 50%; border: 2px solid var(--ink); background: #fff; } .ax-line b.yes { background: var(--ink); }
.ax-ends { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 16px; } .ax-ends button { margin: 0 4px 4px 0; padding: 3px 8px; }`;
