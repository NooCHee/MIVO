
const panel = document.getElementById("optionsPanel");

const options = {
    Water: ["I'm thirsty", "I need help drinking", "Warm water", "Cold Water", "Tea", "Juice"],
    Food: ["I'm hungry", "I want something to eat", "I don't like this food"],
    Pain: ["My head hurts", "My chest hurts", "My stomach hurts", "My back hurts", "My arm hurts", "My leg hurts"],
    Toilet: ["I need the toilet", "I need help using the toilet"],
    Sleep: ["I want to sleep in bed", "I want to Incline nap"],
    TurnMe: ["Turn me left", "Turn me right", "Please change my position"],
    Help: ["I need help", "Please call my caretaker"]
};

// AAC BUTTONS

function showOptions(category) {
    panel.innerHTML = "";

    const selectedOptions = options[category];

    for (const phrase of selectedOptions) {
        const btn = document.createElement("button");
        btn.classList.add("optionButton");
        btn.textContent = phrase;
        panel.appendChild(btn);
    }
}

const categoryButtons = document.querySelectorAll("[data-category]");

categoryButtons.forEach(button => {
    button.addEventListener("click", function () {
        const category = this.dataset.category;
        showOptions(category);
    });
});


// SENSOR ELEMENTS

const heartRateValue = document.getElementById("heartRateValue");
const spo2Value = document.getElementById("spo2Value");
const patientStatus = document.getElementById("patientStatus");
const alertMessage = document.getElementById("alertMessage");
const monitoringPanel = document.querySelector(".MonitoringPanel");

let serialPort = null;
let isReading = false;


// PROCESS SENSOR DATA

function processSensorLine(line) {
    if (!line) return;

    console.log("Sensor:", line);

    const bpmMatch = line.match(/Heart Rate:\s*([\d.]+)\s*BPM/i);
    const spo2Match = line.match(/SpO2 estimate:\s*([\d.]+)%/i);

    if (bpmMatch) {
        const bpm = Number(bpmMatch[1]);
        heartRateValue.textContent = `${Math.round(bpm)} BPM`;

        patientStatus.textContent = "Reading received";

        if (bpm >= 75 && bpm <= 100) {
            alertMessage.textContent = "NO ACTIVE ALERTS";
            alertMessage.style.color = "";
        }
    }

    if (spo2Match) {
        spo2Value.textContent = ` | SpO₂: ${spo2Match[1]}%`;
    } else if (/SpO2 estimate:\s*Unavailable/i.test(line)) {
        spo2Value.textContent = " | SpO₂: --%";
    }

    if (/ALERT:\s*LOW HEART RATE/i.test(line)) {
        alertMessage.textContent = "LOW HEART RATE (DEMO)";
        alertMessage.style.color = "red";
        patientStatus.textContent = "Check sensor reading";
    }

    else if (/ALERT:\s*HIGH HEART RATE/i.test(line)) {
        alertMessage.textContent = "HIGH HEART RATE (DEMO)";
        alertMessage.style.color = "red";
        patientStatus.textContent = "Check sensor reading";
    }

    else if (/ALERT:\s*LOW SPO2/i.test(line)) {
        alertMessage.textContent = "LOW SpO₂ (DEMO)";
        alertMessage.style.color = "red";
        patientStatus.textContent = "Check sensor reading";
    }

    if (/SIGNAL UNRELIABLE/i.test(line)) {
        patientStatus.textContent = "Signal unreliable - keep still";
    }

    else if (/SIGNAL LOST/i.test(line)) {
        patientStatus.textContent = "Signal lost - place finger";
        heartRateValue.textContent = "-- BPM";
        spo2Value.textContent = " | SpO₂: --%";
    }

    else if (/Measuring/i.test(line)) {
        patientStatus.textContent = "Measuring...";
    }

    else if (/Place your finger/i.test(line)) {
        patientStatus.textContent = "Place finger on sensor";
        heartRateValue.textContent = "-- BPM";
        spo2Value.textContent = " | SpO₂: --%";
    }
}


// READ SERIAL DATA

async function connectToSensor(port) {
    if (isReading) return;

    serialPort = port;

    try {
        await port.open({ baudRate: 115200 });

        isReading = true;
        patientStatus.textContent = "Sensor connected";

        const reader = port.readable.getReader();
        const decoder = new TextDecoder();

        let buffer = "";

        try {
            while (true) {
                const { value, done } = await reader.read();

                if (done) break;

                buffer += decoder.decode(value, { stream: true });

                const lines = buffer.split(/\r?\n/);
                buffer = lines.pop();

                for (const line of lines) {
                    processSensorLine(line.trim());
                }
            }
        } finally {
            reader.releaseLock();
        }

    } catch (error) {
        console.error("Sensor connection error:", error);
        patientStatus.textContent = "Sensor disconnected";
    } finally {
        isReading = false;
        serialPort = null;

        try {
            if (port.readable) {
                await port.close();
            }
        } catch (error) {
            console.log("Port already closed.");
        }
    }
}


// FIRST-TIME CONNECTION
// Click the monitoring panel to grant browser permission.

monitoringPanel.addEventListener("click", async () => {
    if (!("serial" in navigator)) {
        patientStatus.textContent =
            "Use Chrome or Edge on localhost";
        return;
    }

    if (isReading) return;

    try {
        const ports = await navigator.serial.getPorts();

        if (ports.length > 0) {
            await connectToSensor(ports[0]);
        } else {
            const port = await navigator.serial.requestPort();
            await connectToSensor(port);
        }

    } catch (error) {
        console.error("Connection cancelled or failed:", error);

        if (error.name !== "NotFoundError") {
            patientStatus.textContent = "Connection failed";
        }
    }
});


// AUTOMATIC RECONNECTION AFTER PERMISSION

async function reconnectAuthorizedSensor() {
    if (!("serial" in navigator)) return;

    try {
        const ports = await navigator.serial.getPorts();

        if (ports.length > 0 && !isReading) {
            connectToSensor(ports[0]);
        }
    } catch (error) {
        console.error("Automatic connection failed:", error);
    }
}

if ("serial" in navigator) {
    navigator.serial.addEventListener("connect", event => {
        if (!isReading && !serialPort) {
            connectToSensor(event.target);
        }
    });

    navigator.serial.addEventListener("disconnect", () => {
        patientStatus.textContent = "Sensor disconnected";
        heartRateValue.textContent = "-- BPM";
        spo2Value.textContent = " | SpO₂: --%";
        alertMessage.textContent = "NO ACTIVE ALERTS";
        alertMessage.style.color = "";
    });

    reconnectAuthorizedSensor();
}
