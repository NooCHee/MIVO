
const panel = document.getElementById("optionsPanel");

const options = {
    Water: ["I'm thirsty", "I need help drinking", "Warm water", "Cold Water", "Tea", "Juice"],
    Food: ["I'm hungry", "I want something to eat", "I don't like this food"],
    Pain: ["My head hurts", "My chest hurts", "My stomach hurts", "My back hurts", "My arm hurts", "My leg hurts"],
    Toilet: ["I need the toilet", "I need help using the toilet"],
    Sleep: ["I want to sleep in bed", "I want to Incline nap"],
    TurnMe: ["Turn me left", "Turn me right", "Please change my position"],
    No: ["No"],
    Yes: ["Yes"],
    Help: ["I need help", "Please call my caretaker"]
};

// SETTINGS
const LOW_BPM = 75;
const HIGH_BPM = 100;
const ALERT_CONFIRM = 4;

// AAC VOICE OUTPUT
function speak(message) {
    if (!window.speechSynthesis) {
        alert("Text-to-speech is not supported in this browser.");
        return;
    }

    window.speechSynthesis.cancel();

    const voices = window.speechSynthesis.getVoices();

    const femaleVoice = voices.find(voice =>
        /female|zira|samantha|aria|jenny/i.test(voice.name)
    );

    const speech = new SpeechSynthesisUtterance(message);

    speech.voice = femaleVoice || null;
    speech.lang = "en-US";
    speech.rate = 0.9;
    speech.pitch = 1.1;
    speech.volume = 1;

    window.speechSynthesis.speak(speech);
}
function showOptions(category) {
    panel.innerHTML = "";

    const selectedOptions = options[category];
    if (!selectedOptions) return;

    for (const phrase of selectedOptions) {
        const btn = document.createElement("button");
        btn.classList.add("optionButton");
        btn.textContent = phrase;

        btn.addEventListener("click", () => {
            speak(phrase);
        });

        panel.appendChild(btn);
    }
}


const categoryButtons = Array.from(
    document.querySelectorAll("[data-category]")
);

let currentCategory = null;
let selectedCategoryIndex = 0;
let selectedOptionIndex = 0;

function getOptionButtons() {
    return Array.from(panel.querySelectorAll(".optionButton"));
}

function highlightCurrent() {
    categoryButtons.forEach(btn => {
        btn.style.outline = "";
    });

    const optionButtons = getOptionButtons();

    optionButtons.forEach(btn => {
        btn.style.outline = "";
    });

    const selected = currentCategory
        ? optionButtons[selectedOptionIndex]
        : categoryButtons[selectedCategoryIndex];

    if (selected) {
        selected.style.outline = "4px solid #45B1E8";
        selected.style.outlineOffset = "3px";
    }
}

categoryButtons.forEach((button, index) => {
    button.addEventListener("click", function () {
        currentCategory = this.dataset.category;
        selectedCategoryIndex = index;
        selectedOptionIndex = 0;

        speak(currentCategory);
        showOptions(currentCategory);
        highlightCurrent();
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

// ALERT TRACKING

let lowCount = 0;
let highCount = 0;
let lastSpokenAlert = "";

function resetAlerts() {
    lowCount = 0;
    highCount = 0;
    lastSpokenAlert = "";

    alertMessage.textContent = "NO ACTIVE ALERTS";
    alertMessage.style.color = "";
}

function showAlert(type) {
    let message = "";

    if (type === "LOW") {
        message = "LOW HEART RATE (DEMO)";
    } else if (type === "HIGH") {
        message = "HIGH HEART RATE (DEMO)";
    } else if (type === "SPO2") {
        message = "LOW SpO₂ (DEMO)";
    } else {
        return;
    }

    alertMessage.textContent = message;
    alertMessage.style.color = "red";
    patientStatus.textContent = "Check sensor reading";

    if (lastSpokenAlert !== type) {
        lastSpokenAlert = type;

        if (type === "LOW") {
            speak("Warning. Low heart rate.");
        } else if (type === "HIGH") {
            speak("Warning. High heart rate.");
        } else if (type === "SPO2") {
            speak("Warning. Low oxygen saturation estimate.");
        }
    }
}


// PROCESS SENSOR DATA

function processSensorLine(line) {
    if (!line) return;

    console.log("Sensor:", line);

    const bpmMatch = line.match(/Heart Rate:\s*([\d.]+)\s*BPM/i);
    const spo2Match = line.match(/SpO2 estimate:\s*([\d.]+)%/i);

    // HEART RATE

    if (bpmMatch) {
        const bpm = Number(bpmMatch[1]);

        heartRateValue.textContent = `${Math.round(bpm)} BPM`;
        patientStatus.textContent = "Reading received";

        if (bpm < LOW_BPM) {
            lowCount++;
            highCount = 0;

            if (lowCount >= ALERT_CONFIRM) {
                showAlert("LOW");
            }
        }

        else if (bpm > HIGH_BPM) {
            highCount++;
            lowCount = 0;

            if (highCount >= ALERT_CONFIRM) {
                showAlert("HIGH");
            }
        }

        else {
            lowCount = 0;
            highCount = 0;
            resetAlerts();
        }
    }

    // BLOOD OXYGEN ESTIMATE

    if (spo2Match) {
        const spo2 = Number(spo2Match[1]);
        spo2Value.textContent = ` | SpO₂: ${spo2}%`;
    }

    else if (/SpO2 estimate:\s*Unavailable/i.test(line)) {
        spo2Value.textContent = " | SpO₂: --%";
    }

    // ESP32 ALERT MESSAGES

    if (/ALERT:\s*LOW HEART RATE/i.test(line)) {
        showAlert("LOW");
    }

    else if (/ALERT:\s*HIGH HEART RATE/i.test(line)) {
        showAlert("HIGH");
    }

    else if (/ALERT:\s*LOW SpO2/i.test(line)) {
        showAlert("SPO2");
    }

    // SENSOR STATUS

    if (/SIGNAL UNRELIABLE/i.test(line)) {
        patientStatus.textContent = "Signal unreliable - keep still";
    }

    else if (/SIGNAL LOST/i.test(line)) {
        patientStatus.textContent = "Signal lost - place finger";
        heartRateValue.textContent = "-- BPM";
        spo2Value.textContent = " | SpO₂: --%";
        lowCount = 0;
        highCount = 0;
        resetAlerts();
    }

    else if (/Measuring/i.test(line)) {
        patientStatus.textContent = "Measuring...";
    }

    else if (/Place your finger/i.test(line)) {
        patientStatus.textContent = "Place finger on sensor";
        heartRateValue.textContent = "-- BPM";
        spo2Value.textContent = " | SpO₂: --%";
        lowCount = 0;
        highCount = 0;
        resetAlerts();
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

monitoringPanel.addEventListener("click", async () => {
    if (!("serial" in navigator)) {
        patientStatus.textContent = "Use Chrome or Edge on localhost";
        return;
    }

    if (isReading) return;

    // Initialize speech from a user interaction.
    if ("speechSynthesis" in window) {
        window.speechSynthesis.getVoices();
    }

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


// AUTOMATIC RECONNECTION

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
        resetAlerts();
    });

    reconnectAuthorizedSensor();
}

const gestureSocket = new WebSocket("ws://localhost:8765");

gestureSocket.onopen = () => {
    gestureSocket.send("AAC");
    console.log("MIVO gesture connection established");
};

gestureSocket.onmessage = (event) => {
    const gesture = event.data;
    console.log("Received gesture:", gesture);

    const optionButtons = getOptionButtons();

    // Eyebrows: move highlight
    if (gesture === "EYEBROWS RAISED") {

        if (!currentCategory) {
            selectedCategoryIndex =
                (selectedCategoryIndex + 1) % categoryButtons.length;
        } else if (optionButtons.length > 0) {
            selectedOptionIndex =
                (selectedOptionIndex + 1) % optionButtons.length;
        }

        highlightCurrent();
    }

    // Squint: select category
    else if (gesture === "SQUINT" && !currentCategory) {
        categoryButtons[selectedCategoryIndex]?.click();
    }

    // Blink: select and speak phrase
    else if (gesture === "BLINK" && currentCategory) {
        optionButtons[selectedOptionIndex]?.click();
    }

    // Mouth open: return to categories
    else if (gesture === "MOUTH OPEN" && currentCategory) {
        currentCategory = null;
        selectedOptionIndex = 0;
        panel.innerHTML = "";
        highlightCurrent();
    }
};

gestureSocket.onclose = () => {
    console.log("MIVO gesture connection closed");
};
