"use client";

import { useEffect, useState } from "react";
import axios from "axios";

interface Driver {
    code: string;
    name: string;
    team: string;
}

interface DriverSelectorProps {
    onSelectDriver: (driverCode: string) => void;
    selectedDriver: string | null;
    year: number;
    gp: string;
    session: string;
}

const DriverSelector = ({
    onSelectDriver,
    selectedDriver,
    year,
    gp,
    session,
}: DriverSelectorProps) => {
    const [drivers, setDrivers] = useState<Driver[]>([]);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        const fetchDrivers = async () => {
            setLoading(true);
            try {
                const response = await axios.get(
                    `http://localhost:8000/api/session/${year}/${gp}/${session}/drivers`
                );
                setDrivers(response.data);
            } catch (error) {
                console.error("Error fetching drivers:", error);
            } finally {
                setLoading(false);
            }
        };

        fetchDrivers();
    }, [year, gp, session]);

    return (
        <div className="flex flex-col gap-2">
            <label className="text-sm text-neutral-400">Select Driver</label>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                {loading ? (
                    <div className="text-neutral-500 text-sm">Loading drivers...</div>
                ) : (
                    drivers.map((driver) => (
                        <button
                            key={driver.code}
                            onClick={() => onSelectDriver(driver.code)}
                            className={`
                p-2 rounded-lg border text-sm font-medium transition-colors
                ${selectedDriver === driver.code
                                    ? "bg-red-600 border-red-500 text-white"
                                    : "bg-neutral-800 border-neutral-700 text-neutral-300 hover:bg-neutral-700"
                                }
              `}
                        >
                            {driver.code} <span className="text-xs opacity-50 block">{driver.team}</span>
                        </button>
                    ))
                )}
            </div>
        </div>
    );
};

export default DriverSelector;
