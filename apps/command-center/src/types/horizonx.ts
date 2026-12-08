/**
 * Shape of the live snapshot served by HorizonX (`mqtt_live_dashboard.py`).
 * Mirrors `DashboardState.snapshot()` on the Python side — keep in sync.
 */
export interface HorizonxRoom {
  id: string;
  building_id: string;
  building: string;
  room: string;
  kw: number;
}

export interface HorizonxBuilding {
  id: string;
  name: string;
  full_name: string;
  kw: number;
}

export interface HorizonxTimelinePoint {
  ts: string;
  kw: number;
}

export interface HorizonxRecent {
  time: string;
  building: string;
  room: string;
  kw: number;
}

export interface HorizonxSnapshot {
  campus: string;
  total_messages: number;
  power_messages: number;
  last_event_ts: string | null;
  campus_load_kw: number;
  active_rooms: number;
  timeline: HorizonxTimelinePoint[];
  rooms: HorizonxRoom[];
  buildings: HorizonxBuilding[];
  recent: HorizonxRecent[];
  mqtt_ready?: boolean;
}

/** Envelope pushed on the `/events` SSE channel. */
export interface HorizonxSseEvent {
  type: "snapshot" | "update";
  data: HorizonxSnapshot;
}
