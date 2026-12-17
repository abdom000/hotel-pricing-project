import { useCallback, useEffect, useRef, useState } from "react";
import { ErrorMessage } from "./ErrorMessage";
import { Months } from "./Months";
import { type CalendarDay, getCalendar, isRefused, listRoomTypes, type RoomType } from "./server";

// What the screen knows. As long as something is missing and nothing has failed, it is loading.
type Known = { roomTypes?: RoomType[]; chosen?: RoomType; days?: CalendarDay[]; error?: unknown };

/** SCR-2 in docs/08, without the parts that docs/12 leaves out. */
export function Calendar({ onUserChanged }: { onUserChanged: () => void }) {
  const [{ roomTypes, chosen, days, error }, setKnown] = useState<Known>({});
  const newestQuestion = useRef<symbol>(undefined);

  /** Asks for the days of the chosen room type, and before that for the room types if they are not
   * given. */
  const load = useCallback(
    async (roomTypes?: RoomType[]) => {
      // Only the newest question may change the screen. Otherwise a late answer would put the prices
      // of one room type under the name of another.
      const question = Symbol();
      newestQuestion.current = question;
      const isLate = () => newestQuestion.current !== question;

      let known: Known = { roomTypes, chosen: findChosen(roomTypes) };
      setKnown(known);
      try {
        if (!known.roomTypes) {
          const answer = await listRoomTypes();
          if (isLate()) return;
          known = { roomTypes: answer, chosen: findChosen(answer) };
          setKnown(known);
        }
        if (!known.chosen) return;
        const days = await getCalendar(known.chosen.id);
        if (!isLate()) setKnown({ ...known, days });
      } catch (error) {
        if (isLate()) return;
        // The session has ended, or somebody else has signed in in another tab.
        if (isRefused(error, "not_signed_in") || isRefused(error, "not_allowed")) onUserChanged();
        else setKnown({ ...known, error });
      }
    },
    [onUserChanged],
  );

  useEffect(() => {
    load();
    return () => {
      newestQuestion.current = undefined;
    };
  }, [load]);

  function choose(id: string) {
    history.replaceState(null, "", `?room_type=${id}`);
    load(roomTypes);
  }

  const isEmpty = roomTypes?.length === 0;
  const isLoading = !isEmpty && !days && error === undefined;
  return (
    <>
      <h1>Calendar</h1>
      {roomTypes && chosen && (
        <div className="field">
          <label htmlFor="room-type">Room type</label>
          <select
            id="room-type"
            value={chosen.id}
            onChange={(event) => choose(event.currentTarget.value)}
          >
            {roomTypes.map(({ id, name }) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
        </div>
      )}
      <p role="status">{isLoading && "Loading the calendar"}</p>
      {isEmpty && <p>No room types yet</p>}
      {error !== undefined && (
        <ErrorMessage error={error}>
          The calendar could not be loaded.{" "}
          <button type="button" onClick={() => load()}>
            Try again
          </button>
        </ErrorMessage>
      )}
      {chosen && error === undefined && (
        <p className="explanation">
          {/* A closed selection field may cut a long name off. */}
          <strong>{chosen.name}</strong>
          <small>Demand level and recommended price in roubles</small>
        </p>
      )}
      {(isLoading || days) && <Months days={days} />}
    </>
  );
}

/** The room type in the address, so it stays after a reload. Otherwise the first one (docs/08,
 * "Rules for all screens"). */
function findChosen(roomTypes: RoomType[] = []): RoomType | undefined {
  const id = Number(new URLSearchParams(location.search).get("room_type"));
  return roomTypes.find((roomType) => roomType.id === id) ?? roomTypes[0];
}
