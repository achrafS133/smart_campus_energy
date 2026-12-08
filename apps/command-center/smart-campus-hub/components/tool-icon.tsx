import {
  Activity,
  BookOpen,
  Bot,
  Boxes,
  Cpu,
  Database,
  FlaskConical,
  Gauge,
  Layers,
  Radar,
  Server,
  Wifi,
  Zap,
  type LucideIcon,
} from "lucide-react"

const MAP: Record<string, LucideIcon> = {
  activity: Activity,
  "book-open": BookOpen,
  bot: Bot,
  boxes: Boxes,
  cpu: Cpu,
  database: Database,
  "flask-conical": FlaskConical,
  gauge: Gauge,
  layers: Layers,
  radar: Radar,
  server: Server,
  wifi: Wifi,
  zap: Zap,
}

export function ToolIcon({ name, className }: { name: string; className?: string }) {
  const Icon = MAP[name] ?? Server
  return <Icon className={className} />
}
