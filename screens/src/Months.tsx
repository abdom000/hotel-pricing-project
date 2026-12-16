import type { CSSProperties } from "react";
import type { CalendarDay } from "./server";

type Cell = { date: string; level?: CalendarDay["level"]; price?: number };

const LEVELS: Record<CalendarDay["level"], string> = { low: "Low", medium: "Medium", high: "High" };
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const HOUR = 60 * 60 * 1000;

// The browser may be in any time zone. So all dates are read and written in the same one, UTC, and
// none of them moves to the day before or after.
const MONTH = new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
const PRICE = new Intl.NumberFormat("en-US");

/** One cell for every day, under its weekday. Without days it is the empty grid of docs/08, which
 * has the same cells, so nothing moves when the answer arrives. */
export function Months({ days }: { days: CalendarDay[] | undefined }) {
  const highest = Math.max(0, ...(days ?? []).map(({ price }) => price));
  return (
    <div
      className="months"
      aria-busy={days === undefined}
      style={{ "--characters": PRICE.format(highest).length } as CSSProperties}
    >
      {byMonth(days ?? emptyCells()).map(([month, cells]) => (
        <section key={month}>
          <h2>{MONTH.format(new Date(`${month}-01`))}</h2>
          <div className="week">
            {WEEKDAYS.map((name) => (
              <span key={name}>{name}</span>
            ))}
          </div>
          <ol className="week">
            {cells.map(({ date, level, price }) => (
              <li key={date} className={level} style={{ gridColumn: columnOf(date) }}>
                {level !== undefined && price !== undefined && (
                  <>
                    <time dateTime={date}>{new Date(date).getUTCDate()}</time>
                    <span>{LEVELS[level]}</span>
                    <strong>{PRICE.format(price)}</strong>
                  </>
                )}
              </li>
            ))}
          </ol>
        </section>
      ))}
    </div>
  );
}

function byMonth(cells: Cell[]): [string, Cell[]][] {
  const months = new Map<string, Cell[]>();
  for (const cell of cells) {
    const month = cell.date.slice(0, 7);
    months.set(month, [...(months.get(month) ?? []), cell]);
  }
  return [...months];
}

/** 1 for Monday to 7 for Sunday. */
function columnOf(date: string): number {
  return new Date(date).getUTCDay() || 7;
}

/** The dates that the server will most likely send. They only give the empty grid its shape. */
function emptyCells(): Cell[] {
  const nowInKazan = Date.now() + 3 * HOUR;
  return Array.from({ length: 365 }, (_, day) => ({
    date: new Date(nowInKazan + day * 24 * HOUR).toISOString().slice(0, 10),
  }));
}
