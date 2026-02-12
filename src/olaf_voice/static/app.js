// Olaf Voice - Client-side application
class OlafVoice {
    constructor() {
        // State
        this.isCallActive = false;
        this.isRecording = false;
        this.isMuted = false;
        this.isMusicEnabled = true;
        this.isVADEnabled = true;
        this.isRunningMode = false;
        this.callStartTime = null;
        this.timerInterval = null;

        // WebSocket
        this.ws = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;

        // Audio context and nodes
        this.audioContext = null;
        this.musicOscillator = null;
        this.musicGain = null;
        this.masterGain = null;
        this.analyser = null;
        this.mediaStream = null;
        this.mediaRecorder = null;
        this.audioChunks = [];

        // Visualizer
        this.canvas = null;
        this.canvasContext = null;
        this.animationFrameId = null;

        // DOM elements
        this.elements = {};

        this.init();
    }

    init() {
        // Get DOM elements
        this.elements = {
            callButton: document.getElementById('callButton'),
            callButtonLabel: document.getElementById('callButtonLabel'),
            callTimer: document.getElementById('callTimer'),
            status: document.getElementById('status'),
            muteButton: document.getElementById('muteButton'),
            musicButton: document.getElementById('musicButton'),
            vadButton: document.getElementById('vadButton'),
            runningButton: document.getElementById('runningButton'),
            volumeSlider: document.getElementById('volumeSlider'),
            pttIndicator: document.getElementById('pttIndicator'),
            transcript: document.getElementById('transcript'),
            transcriptContent: document.getElementById('transcriptContent'),
            canvas: document.getElementById('visualizer'),
        };

        this.canvas = this.elements.canvas;
        this.canvasContext = this.canvas.getContext('2d');

        // Setup canvas size
        this.resizeCanvas();
        window.addEventListener('resize', () => this.resizeCanvas());

        // Setup event listeners
        this.setupEventListeners();

        // Initialize visualizer
        this.startVisualizer();
    }

    setupEventListeners() {
        // Call button
        this.elements.callButton.addEventListener('click', () => this.toggleCall());

        // Control buttons
        this.elements.muteButton.addEventListener('click', () => this.toggleMute());
        this.elements.musicButton.addEventListener('click', () => this.toggleMusic());
        this.elements.vadButton.addEventListener('click', () => this.toggleVAD());
        this.elements.runningButton.addEventListener('click', () => this.toggleRunningMode());

        // Volume slider
        this.elements.volumeSlider.addEventListener('input', (e) => {
            if (this.masterGain) {
                this.masterGain.gain.value = e.target.value / 100;
            }
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.code === 'Space' && !this.isVADEnabled && this.isCallActive) {
                e.preventDefault();
                this.startRecording();
            }
        });

        document.addEventListener('keyup', (e) => {
            if (e.code === 'Space' && !this.isVADEnabled && this.isCallActive) {
                e.preventDefault();
                this.stopRecording();
            }
        });
    }

    resizeCanvas() {
        const rect = this.canvas.getBoundingClientRect();
        this.canvas.width = rect.width * window.devicePixelRatio;
        this.canvas.height = rect.height * window.devicePixelRatio;
        this.canvasContext.scale(window.devicePixelRatio, window.devicePixelRatio);
    }

    async toggleCall() {
        if (!this.isCallActive) {
            await this.startCall();
        } else {
            await this.endCall();
        }
    }

    async startCall() {
        try {
            // Initialize audio context
            if (!this.audioContext) {
                this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            }

            // Resume audio context if suspended
            if (this.audioContext.state === 'suspended') {
                await this.audioContext.resume();
            }

            // Setup audio nodes
            this.setupAudioNodes();

            // Request microphone access
            this.mediaStream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true,
                }
            });

            // Connect WebSocket
            await this.connectWebSocket();

            // Start background music if enabled
            if (this.isMusicEnabled) {
                this.startMusic();
            }

            // Update UI
            this.isCallActive = true;
            this.elements.callButton.classList.add('active');
            this.elements.callButtonLabel.textContent = 'End Call';
            this.elements.muteButton.disabled = false;
            this.updateStatus('Connected');

            // Start call timer
            this.callStartTime = Date.now();
            this.timerInterval = setInterval(() => this.updateTimer(), 1000);

            // Start recording if VAD is enabled
            if (this.isVADEnabled) {
                this.startContinuousRecording();
            } else {
                this.elements.pttIndicator.classList.remove('hidden');
            }

        } catch (error) {
            console.error('Failed to start call:', error);
            alert('Failed to start call: ' + error.message);
            await this.endCall();
        }
    }

    async endCall() {
        // Stop recording
        this.stopRecording();

        // Stop music
        this.stopMusic();

        // Close WebSocket
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }

        // Stop media stream
        if (this.mediaStream) {
            this.mediaStream.getTracks().forEach(track => track.stop());
            this.mediaStream = null;
        }

        // Stop timer
        if (this.timerInterval) {
            clearInterval(this.timerInterval);
            this.timerInterval = null;
        }

        // Update UI
        this.isCallActive = false;
        this.elements.callButton.classList.remove('active');
        this.elements.callButtonLabel.textContent = 'Start Call';
        this.elements.muteButton.disabled = true;
        this.elements.callTimer.textContent = '00:00';
        this.elements.pttIndicator.classList.add('hidden');
        this.updateStatus('Ready to talk');
    }

    setupAudioNodes() {
        // Create master gain
        this.masterGain = this.audioContext.createGain();
        this.masterGain.gain.value = this.elements.volumeSlider.value / 100;
        this.masterGain.connect(this.audioContext.destination);

        // Create analyser for visualizer
        this.analyser = this.audioContext.createAnalyser();
        this.analyser.fftSize = 2048;
        this.analyser.connect(this.masterGain);

        // Create music gain (for ducking)
        this.musicGain = this.audioContext.createGain();
        this.musicGain.gain.value = 0.3;
        this.musicGain.connect(this.analyser);
    }

    startMusic() {
        if (!this.audioContext || this.musicOscillator) return;

        // Create lo-fi ambient sound using oscillators
        const osc1 = this.audioContext.createOscillator();
        const osc2 = this.audioContext.createOscillator();
        const osc3 = this.audioContext.createOscillator();

        const filter = this.audioContext.createBiquadFilter();
        filter.type = 'lowpass';
        filter.frequency.value = 800;

        const lfo = this.audioContext.createOscillator();
        const lfoGain = this.audioContext.createGain();
        lfoGain.gain.value = 50;

        lfo.frequency.value = 0.3;
        lfo.connect(lfoGain);
        lfoGain.connect(filter.frequency);

        osc1.type = 'sine';
        osc1.frequency.value = 220;

        osc2.type = 'sine';
        osc2.frequency.value = 220 * 1.5;

        osc3.type = 'triangle';
        osc3.frequency.value = 110;

        const gain1 = this.audioContext.createGain();
        const gain2 = this.audioContext.createGain();
        const gain3 = this.audioContext.createGain();

        gain1.gain.value = 0.1;
        gain2.gain.value = 0.05;
        gain3.gain.value = 0.08;

        osc1.connect(gain1);
        osc2.connect(gain2);
        osc3.connect(gain3);

        gain1.connect(filter);
        gain2.connect(filter);
        gain3.connect(filter);

        filter.connect(this.musicGain);

        osc1.start();
        osc2.start();
        osc3.start();
        lfo.start();

        this.musicOscillator = { osc1, osc2, osc3, lfo };
    }

    stopMusic() {
        if (this.musicOscillator) {
            try {
                this.musicOscillator.osc1.stop();
                this.musicOscillator.osc2.stop();
                this.musicOscillator.osc3.stop();
                this.musicOscillator.lfo.stop();
            } catch (e) {
                // Already stopped
            }
            this.musicOscillator = null;
        }
    }

    duckMusic() {
        if (this.musicGain) {
            this.musicGain.gain.linearRampToValueAtTime(
                0.1,
                this.audioContext.currentTime + 0.3
            );
        }
    }

    restoreMusic() {
        if (this.musicGain) {
            this.musicGain.gain.linearRampToValueAtTime(
                0.3,
                this.audioContext.currentTime + 0.5
            );
        }
    }

    async connectWebSocket() {
        return new Promise((resolve, reject) => {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws`;

            this.ws = new WebSocket(wsUrl);

            this.ws.onopen = () => {
                console.log('WebSocket connected');
                this.reconnectAttempts = 0;
                resolve();
            };

            this.ws.onmessage = (event) => {
                this.handleWebSocketMessage(JSON.parse(event.data));
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                reject(error);
            };

            this.ws.onclose = () => {
                console.log('WebSocket closed');
                if (this.isCallActive && this.reconnectAttempts < this.maxReconnectAttempts) {
                    this.reconnectAttempts++;
                    setTimeout(() => this.connectWebSocket(), 2000);
                }
            };
        });
    }

    handleWebSocketMessage(message) {
        console.log('Received message:', message.type);

        switch (message.type) {
            case 'status':
                this.updateStatus(message.status);
                break;

            case 'transcription':
                this.addToTranscript('You', message.text);
                break;

            case 'ai_response':
                this.addToTranscript('Olaf', message.text);
                break;

            case 'audio':
                this.playAudio(message.data);
                break;

            case 'error':
                console.error('Server error:', message.message);
                this.updateStatus('Error: ' + message.message);
                break;

            case 'pong':
                // Heartbeat response
                break;
        }
    }

    updateStatus(status) {
        const statusMap = {
            'idle': 'Ready',
            'transcribing': 'Listening...',
            'thinking': 'Thinking...',
            'synthesizing': 'Speaking...',
            'Connected': 'Connected'
        };

        const text = statusMap[status] || status;
        this.elements.status.textContent = text;

        // Update status class for styling
        this.elements.status.className = 'status';
        if (status === 'transcribing') {
            this.elements.status.classList.add('listening');
        } else if (status === 'thinking' || status === 'synthesizing') {
            this.elements.status.classList.add('thinking');
        }
    }

    addToTranscript(speaker, text) {
        const entry = document.createElement('div');
        entry.innerHTML = `<strong>${speaker}:</strong> ${text}`;
        this.elements.transcriptContent.appendChild(entry);
        this.elements.transcriptContent.scrollTop = this.elements.transcriptContent.scrollHeight;
    }

    async playAudio(base64Data) {
        try {
            // Duck background music
            this.duckMusic();

            // Decode base64 to array buffer
            const binaryString = atob(base64Data);
            const bytes = new Uint8Array(binaryString.length);
            for (let i = 0; i < binaryString.length; i++) {
                bytes[i] = binaryString.charCodeAt(i);
            }

            // Decode audio data
            const audioBuffer = await this.audioContext.decodeAudioData(bytes.buffer);

            // Create and play source
            const source = this.audioContext.createBufferSource();
            source.buffer = audioBuffer;
            source.connect(this.analyser);

            source.onended = () => {
                this.restoreMusic();
                this.updateStatus('idle');
            };

            source.start();

        } catch (error) {
            console.error('Failed to play audio:', error);
            this.restoreMusic();
        }
    }

    startContinuousRecording() {
        // For VAD mode, continuously record and send audio chunks
        this.startRecording();
    }

    startRecording() {
        if (this.isRecording || !this.mediaStream || this.isMuted) return;

        this.audioChunks = [];
        this.mediaRecorder = new MediaRecorder(this.mediaStream, {
            mimeType: 'audio/webm'
        });

        this.mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                this.audioChunks.push(event.data);
            }
        };

        this.mediaRecorder.onstop = () => {
            if (this.audioChunks.length > 0) {
                const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
                this.sendAudio(audioBlob);
            }
            this.audioChunks = [];

            // In VAD mode, restart recording after a short delay
            if (this.isVADEnabled && this.isCallActive && !this.isMuted) {
                setTimeout(() => this.startRecording(), 100);
            }
        };

        this.mediaRecorder.start();
        this.isRecording = true;

        // Auto-stop after 10 seconds (prevents huge chunks)
        setTimeout(() => {
            if (this.isRecording) {
                this.stopRecording();
            }
        }, 10000);
    }

    stopRecording() {
        if (!this.isRecording || !this.mediaRecorder) return;

        this.mediaRecorder.stop();
        this.isRecording = false;
    }

    async sendAudio(audioBlob) {
        if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
            console.error('WebSocket not connected');
            return;
        }

        try {
            // Convert blob to base64
            const arrayBuffer = await audioBlob.arrayBuffer();
            const bytes = new Uint8Array(arrayBuffer);
            let binary = '';
            for (let i = 0; i < bytes.length; i++) {
                binary += String.fromCharCode(bytes[i]);
            }
            const base64 = btoa(binary);

            // Send to server
            this.ws.send(JSON.stringify({
                type: 'audio',
                data: base64
            }));

        } catch (error) {
            console.error('Failed to send audio:', error);
        }
    }

    toggleMute() {
        this.isMuted = !this.isMuted;
        this.elements.muteButton.classList.toggle('active', this.isMuted);

        if (this.mediaStream) {
            this.mediaStream.getAudioTracks().forEach(track => {
                track.enabled = !this.isMuted;
            });
        }

        if (this.isMuted && this.isRecording) {
            this.stopRecording();
        }
    }

    toggleMusic() {
        this.isMusicEnabled = !this.isMusicEnabled;
        this.elements.musicButton.classList.toggle('active', this.isMusicEnabled);

        if (this.isMusicEnabled && this.isCallActive) {
            this.startMusic();
        } else {
            this.stopMusic();
        }
    }

    toggleVAD() {
        this.isVADEnabled = !this.isVADEnabled;
        this.elements.vadButton.classList.toggle('active', this.isVADEnabled);

        if (this.isCallActive) {
            if (this.isVADEnabled) {
                this.elements.pttIndicator.classList.add('hidden');
                this.startContinuousRecording();
            } else {
                this.elements.pttIndicator.classList.remove('hidden');
                this.stopRecording();
            }
        }
    }

    toggleRunningMode() {
        this.isRunningMode = !this.isRunningMode;
        this.elements.runningButton.classList.toggle('active', this.isRunningMode);
        document.body.classList.toggle('running-mode', this.isRunningMode);
    }

    updateTimer() {
        if (!this.callStartTime) return;

        const elapsed = Math.floor((Date.now() - this.callStartTime) / 1000);
        const minutes = Math.floor(elapsed / 60);
        const seconds = elapsed % 60;

        this.elements.callTimer.textContent = 
            `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
    }

    startVisualizer() {
        const draw = () => {
            this.animationFrameId = requestAnimationFrame(draw);

            const width = this.canvas.width / window.devicePixelRatio;
            const height = this.canvas.height / window.devicePixelRatio;

            this.canvasContext.fillStyle = '#1f2937';
            this.canvasContext.fillRect(0, 0, width, height);

            if (!this.analyser) {
                // Draw idle state
                this.drawIdleVisualizer(width, height);
                return;
            }

            // Draw waveform
            const bufferLength = this.analyser.frequencyBinCount;
            const dataArray = new Uint8Array(bufferLength);
            this.analyser.getByteTimeDomainData(dataArray);

            this.canvasContext.lineWidth = 2;
            this.canvasContext.strokeStyle = '#3b82f6';
            this.canvasContext.beginPath();

            const sliceWidth = width / bufferLength;
            let x = 0;

            for (let i = 0; i < bufferLength; i++) {
                const v = dataArray[i] / 128.0;
                const y = v * height / 2;

                if (i === 0) {
                    this.canvasContext.moveTo(x, y);
                } else {
                    this.canvasContext.lineTo(x, y);
                }

                x += sliceWidth;
            }

            this.canvasContext.lineTo(width, height / 2);
            this.canvasContext.stroke();
        };

        draw();
    }

    drawIdleVisualizer(width, height) {
        const time = Date.now() / 1000;
        const centerY = height / 2;
        const amplitude = 20;
        const frequency = 2;

        this.canvasContext.lineWidth = 2;
        this.canvasContext.strokeStyle = '#3b82f6';
        this.canvasContext.beginPath();

        for (let x = 0; x < width; x++) {
            const y = centerY + Math.sin((x / width) * frequency * Math.PI * 2 + time) * amplitude;
            if (x === 0) {
                this.canvasContext.moveTo(x, y);
            } else {
                this.canvasContext.lineTo(x, y);
            }
        }

        this.canvasContext.stroke();
    }
}

// Initialize app when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => new OlafVoice());
} else {
    new OlafVoice();
}
