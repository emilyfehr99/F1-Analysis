"use client";

import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer,
} from "recharts";

interface TelemetryPoint {
    Distance: number;
    Speed: number;
    Throttle: number;
    Brake: number;
    nGear: number;
    RPM: number;
    Time: number;
}

interface TelemetryChartProps {
    data: TelemetryPoint[];
    driverCode: string;
}

const TelemetryChart = ({ data, driverCode }: TelemetryChartProps) => {
    return (
        <div className="w-full h-[400px] bg-neutral-900/50 p-4 rounded-xl border border-neutral-800">
            <h3 className="text-xl font-russo text-white mb-4">
                Speed Trace - {driverCode}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
                <LineChart
                    data={data}
                    margin={{
                        top: 5,
                        right: 30,
                        left: 20,
                        bottom: 5,
                    }}
                >
                    <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                    <XAxis
                        dataKey="Distance"
                        stroke="#888"
                        tick={{ fill: "#888" }}
                        label={{ value: "Distance (m)", position: "insideBottomRight", offset: -10 }}
                    />
                    <YAxis stroke="#888" tick={{ fill: "#888" }} />
                    <Tooltip
                        contentStyle={{ backgroundColor: "#111", border: "1px solid #333" }}
                        itemStyle={{ color: "#fff" }}
                    />
                    <Legend />
                    <Line
                        type="monotone"
                        dataKey="Speed"
                        stroke="#ef4444" // F1 Red
                        strokeWidth={2}
                        dot={false}
                        activeDot={{ r: 8 }}
                    />
                    <Line
                        type="monotone"
                        dataKey="Throttle"
                        stroke="#22c55e"
                        strokeWidth={1}
                        dot={false}
                        yAxisId="right"
                    />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
};

export default TelemetryChart;
