import { useEffect } from "react";
import { Route, Routes } from "react-router-dom";
import { AppShell } from "./layouts/AppShell";
import { HomePage } from "./pages/HomePage";
import {
  IotStreamPage,
  MlApisPage,
  MonitoringPage,
} from "./pages/CategoryPages";
import { SoutenancePage } from "./pages/SoutenancePage";
import { CommandCenterPage } from "./pages/CommandCenterPage";
import { SettingsPage } from "./pages/SettingsPage";
import { toolRegistry } from "./config/toolRegistry";

function ChatbotRedirect() {
  useEffect(() => {
    window.location.href = toolRegistry.chatbotUrl;
  }, []);
  return <p>Redirection vers Campus Energy Advisor…</p>;
}

export default function App() {
  return (
    <Routes>
      <Route path="command-center" element={<CommandCenterPage />} />
      <Route element={<AppShell />}>
        <Route index element={<HomePage />} />
        <Route path="monitoring" element={<MonitoringPage />} />
        <Route path="ml-apis" element={<MlApisPage />} />
        <Route path="iot-stream" element={<IotStreamPage />} />
        <Route path="soutenance" element={<SoutenancePage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="chatbot" element={<ChatbotRedirect />} />
      </Route>
    </Routes>
  );
}
