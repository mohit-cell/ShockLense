import { EventPulse as EventPulseItem } from "../types/dashboard";
import Panel from "./Panel";

type EventPulseProps = {
  events: EventPulseItem[];
};

const EventPulse = ({ events }: EventPulseProps) => (
  <Panel
    eyebrow="Event pulse"
    title="Global trigger timeline"
    subtitle="A compact event ribbon that reinforces the why behind the moves."
    className="event-panel"
  >
    <div className="event-list">
      {events.map((event) => (
        <article key={event.title} className="event-card">
          <div className="event-card-top">
            <span className="event-date">{event.date}</span>
            <span className="event-type">{event.type}</span>
          </div>
          <h3>{event.title}</h3>
          <p>{event.synopsis}</p>
          <div className="event-card-bottom">
            <span>{event.region}</span>
            <div className="severity-track">
              <div className="severity-fill" style={{ width: `${event.severity}%` }} />
            </div>
            <strong>{event.severity}</strong>
          </div>
        </article>
      ))}
    </div>
  </Panel>
);

export default EventPulse;
