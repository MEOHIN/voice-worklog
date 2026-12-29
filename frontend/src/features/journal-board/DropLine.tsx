// 끌고 있는 항목이 놓일 자리. 자리를 차지하지 않게 겹쳐 그린다
export function DropLine() {
  return <span aria-hidden className="absolute inset-x-0 -top-0.5 h-1 rounded-full bg-brand" />;
}
