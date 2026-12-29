"use client";

// 항목을 끌어 순서를 바꾸거나 다른 칸으로 옮기는 틀. 마우스·터치·키보드(손잡이에서 스페이스 → 화살표 → 스페이스)로 된다.
// 놓을 자리(over.id)는 항목 번호면 그 항목 앞, 칸 이름이면 그 칸 맨 끝이다.
import {
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type Announcements,
  type CollisionDetection,
  type KeyboardCoordinateGetter,
} from "@dnd-kit/core";
import { useState, type ReactNode } from "react";
import type { Item, Section } from "@/lib/api-client";

const STEP: Record<string, number> = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };

type OnMove = (id: number, sectionKey: string, beforeId: number | null) => void;

type Props = {
  sections: Section[];
  items: Item[];
  onMove: OnMove;
  children: ReactNode;
};

export function BoardDnd({ sections, items, onMove, children }: Props) {
  const [dragging, setDragging] = useState<Item | null>(null);

  const itemsIn = (key: string) => items.filter((i) => i.section_key === key);

  // 손가락이 있는 칸에서, 가운데가 손가락보다 아래인 첫 항목 앞. 키보드는 끄는 카드의 왼쪽 위를 본다
  const collision: CollisionDetection = ({
    active,
    collisionRect,
    droppableRects,
    pointerCoordinates,
  }) => {
    const { x, y } = pointerCoordinates ?? { x: collisionRect.left, y: collisionRect.top };
    const section = sections.find((s) => {
      const r = droppableRects.get(s.key);
      return r && x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
    });
    if (!section) return [];
    const before = itemsIn(section.key).find((i) => {
      const r = droppableRects.get(i.id);
      return i.id !== active.id && r && y < r.top + r.height / 2;
    });
    return [{ id: before?.id ?? section.key }];
  };

  // 화살표 한 번에 놓을 자리 하나씩 옮겨 간다. 끌기 시작할 때의 함수가 계속 쓰이므로 dragging 대신 context를 본다
  const nextSection: KeyboardCoordinateGetter = (event, { context }) => {
    const step = STEP[event.code];
    if (!step) return;
    event.preventDefault();
    const slots = sections.flatMap((s) => [
      ...itemsIn(s.key).flatMap((i) => (i.id === context.active?.id ? [] : [i.id])),
      s.key,
    ]);
    const from = slots.findIndex((id) => id === context.over?.id);
    const slot = slots[from + step];
    const rect = context.droppableRects.get(slot);
    return (
      rect && { x: rect.left + 8, y: typeof slot === "number" ? rect.top + 1 : rect.bottom - 8 }
    );
  };
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, { coordinateGetter: nextSection }),
  );

  const place = (id: unknown) => {
    const before = items.find((i) => i.id === id);
    const label = sections.find((s) => s.key === (before?.section_key ?? id))?.label;
    return before ? `${label} 칸, “${before.content}” 앞` : `${label} 칸 맨 끝`;
  };
  const announcements: Announcements = {
    onDragStart: () => "항목을 집었어요.",
    onDragOver: ({ over }) => (over ? `${place(over.id)}에 있어요.` : "칸 밖에 있어요."),
    onDragEnd: ({ over }) => (over ? `${place(over.id)}에 놓았어요.` : "옮기지 않았어요."),
    onDragCancel: () => "옮기지 않았어요.",
  };

  return (
    <DndContext
      id="journal-board"
      sensors={sensors}
      collisionDetection={collision}
      accessibility={{
        announcements,
        screenReaderInstructions: {
          draggable:
            "스페이스를 눌러 집고, 화살표로 자리를 고른 뒤 스페이스로 놓아요. Esc는 취소예요.",
        },
      }}
      onDragStart={({ active }) => setDragging(items.find((i) => i.id === active.id) ?? null)}
      onDragCancel={() => setDragging(null)}
      onDragEnd={({ over }) => {
        setDragging(null);
        if (!dragging || !over) return;
        const before = items.find((i) => i.id === over.id);
        const key = before?.section_key ?? String(over.id);
        const siblings = itemsIn(key);
        const next = siblings[siblings.findIndex((i) => i.id === dragging.id) + 1];
        const stayed = key === dragging.section_key && before?.id === next?.id;
        if (!stayed) onMove(dragging.id, key, before?.id ?? null);
      }}
    >
      {children}
      <DragOverlay dropAnimation={null}>
        {dragging && (
          <p className="cursor-grabbing rounded-2xl bg-surface/70 px-4 py-3 shadow-float">
            {dragging.content}
          </p>
        )}
      </DragOverlay>
    </DndContext>
  );
}
