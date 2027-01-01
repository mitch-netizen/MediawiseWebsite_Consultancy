import BookingCalendar from "./BookingCalendar";

// 2 Jan 2027: booking is the only form. The calendar shows straight away and its own form asks the pre-call
// questions, so nobody types their details twice. People with a question use the HubSpot chat, which shows on
// every page through the HubSpot tracking code.
export default function BookingGate({ id = "book", title = "Book a 20 minute chat", intro }: { id?: string; title?: string; intro?: string }) {
  return (
    <div id={id} className="card featured booking-card" style={{ scrollMarginTop: 100 }}>
      <h2 className="h3-style">{title}</h2>
      <p className="muted" style={{ marginBottom: 20 }}>{intro || "Pick a time that suits. It asks a few quick questions as you book, so we can spend the 20 minutes on what matters to you."}</p>
      <div className="booking-frame">
        <BookingCalendar />
      </div>
      <p className="gate-existing">Got a quick question first? Use the chat in the corner of the page.</p>
    </div>
  );
}
