// "note" already names the text field, so the event type has its own key
export const eventLabelKey = (type) => (type === 'note' ? 'event_note_type' : `event_${type}`);
