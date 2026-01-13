"use client";

import { useState } from "react";
import axios from "axios";
import TelemetryChart from "@/components/TelemetryChart";
import DriverSelector from "@/components/DriverSelector";
import { ArrowLeftRight } from "lucide-react";

export default function Home() {
  const [selectedDriver1, setSelectedDriver1] = useState<string | null>("VER");
  const [selectedDriver2, setSelectedDriver2] = useState<string | null>("ALO");
  const [telemetry1, setTelemetry1] = useState<any[]>([]);
  const [telemetry2, setTelemetry2] = useState<any[]>([]);
  const [loading1, setLoading1] = useState(false);
  const [loading2, setLoading2] = useState(false);

  // Hardcoded for MVP defaults
  const [year, setYear] = useState(2023);
  const [gp, setGp] = useState("Bahrain");
  const [session, setSession] = useState("Q");

  const fetchTelemetry = async (driver: string, setTelemetry: any, setLoading: any) => {
    setLoading(true);
    try {
      const response = await axios.get(
        `http://localhost:8000/api/telemetry/${year}/${gp}/${session}/${driver}`
      );
      setTelemetry(response.data);
    } catch (error) {
      console.error("Error fetching telemetry:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleRunAnalysis = () => {
    if (selectedDriver1) fetchTelemetry(selectedDriver1, setTelemetry1, setLoading1);
    if (selectedDriver2) fetchTelemetry(selectedDriver2, setTelemetry2, setLoading2);
  };

  return (
    <main className="min-h-screen bg-neutral-950 text-white p-8 font-sans">
      <div className="max-w-7xl mx-auto space-y-8">
        <header className="flex items-center justify-between border-b border-neutral-800 pb-6">
          <div>
            <h1 className="text-4xl font-russo bg-gradient-to-r from-red-600 to-red-400 bg-clip-text text-transparent">
              F1 TELEMETRY ANALYSIS
            </h1>
            <p className="text-neutral-400 mt-2">
              Advanced driver style comparison & corner analysis
            </p>
          </div>
          <div className="text-right">
            <div className="text-xs font-mono text-neutral-500">SESSION</div>
            <div className="text-xl font-bold">{year} {gp} - {session}</div>
          </div>
        </header>

        {/* Controls */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 bg-neutral-900/30 p-6 rounded-2xl border border-neutral-800">
          <div className="space-y-4">
            <h2 className="font-russo text-lg text-red-500">DRIVER 1</h2>
            <DriverSelector
              year={year}
              gp={gp}
              session={session}
              selectedDriver={selectedDriver1}
              onSelectDriver={setSelectedDriver1}
            />
          </div>

          <div className="space-y-4">
            <h2 className="font-russo text-lg text-blue-500">DRIVER 2</h2>
            <DriverSelector
              year={year}
              gp={gp}
              session={session}
              selectedDriver={selectedDriver2}
              onSelectDriver={setSelectedDriver2}
            />
          </div>
        </div>

        <div className="flex justify-center">
          <button
            onClick={handleRunAnalysis}
            className="bg-red-600 hover:bg-red-700 text-white font-bold py-3 px-8 rounded-full shadow-lg shadow-red-900/20 transition-all transform hover:scale-105 flex items-center gap-2"
          >
            <ArrowLeftRight size={20} />
            ANALYZE TELEMETRY
          </button>
        </div>

        {/* Visualizations */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {telemetry1.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-2 mb-2">
                <div className="w-3 h-3 rounded-full bg-red-500"></div>
                <span className="font-bold">{selectedDriver1}</span>
              </div>
              <TelemetryChart data={telemetry1} driverCode={selectedDriver1 || ""} />
            </div>
          )}

          {telemetry2.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-2 mb-2">
                <div className="w-3 h-3 rounded-full bg-blue-500"></div>
                <span className="font-bold">{selectedDriver2}</span>
              </div>
              <TelemetryChart data={telemetry2} driverCode={selectedDriver2 || ""} />
            </div>
          )}
        </div>

        {/* Placeholder for Advanced Corner Analysis */}
        {telemetry1.length > 0 && telemetry2.length > 0 && (
          <section className="mt-12 p-6 rounded-2xl bg-neutral-900/50 border border-neutral-800">
            <h2 className="text-2xl font-russo mb-4">CORNER ANALYSIS</h2>
            <p className="text-neutral-400">
              Advanced analysis comparing minimum corner speeds and throttle application points would be displayed here.
              This requires mapped corner data.
            </p>
            <div className="mt-4 grid grid-cols-2 gap-4">
              <div className="p-4 bg-black/40 rounded-lg">
                <div className="text-sm text-neutral-500">Max Speed {selectedDriver1}</div>
                <div className="text-2xl font-mono text-white">{Math.max(...telemetry1.map(t => t.Speed)).toFixed(0)} km/h</div>
              </div>
              <div className="p-4 bg-black/40 rounded-lg">
                <div className="text-sm text-neutral-500">Max Speed {selectedDriver2}</div>
                <div className="text-2xl font-mono text-white">{Math.max(...telemetry2.map(t => t.Speed)).toFixed(0)} km/h</div>
              </div>
            </div>
          </section>
        )}

      </div>
    </main>
  );
}
