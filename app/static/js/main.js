document.addEventListener('DOMContentLoaded', () => {
    // 1. Dark/Light Theme Switcher with LocalStorage persistence
    const themeToggleBtn = document.getElementById('themeToggle');
    const currentTheme = localStorage.getItem('ruralhub_theme') || 'light';
    if (currentTheme === 'dark') {
        document.documentElement.setAttribute('data-theme', 'dark');
        if (themeToggleBtn) themeToggleBtn.textContent = '☀️';
    }

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', () => {
            const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
            if (isDark) {
                document.documentElement.removeAttribute('data-theme');
                localStorage.setItem('ruralhub_theme', 'light');
                themeToggleBtn.textContent = '🌙';
            } else {
                document.documentElement.setAttribute('data-theme', 'dark');
                localStorage.setItem('ruralhub_theme', 'dark');
                themeToggleBtn.textContent = '☀️';
            }
        });
    }

    // 2. Feature 8: Hindi & English Voice-Based Search via Web Speech API
    const voiceBtn = document.getElementById('voiceSearchBtn');
    const voiceStatus = document.getElementById('voiceStatus');

    if (voiceBtn) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            voiceBtn.addEventListener('click', () => {
                const manual = prompt('Voice recognition is not supported on this browser. Type your search in Hindi or English:');
                if (manual) handleVoiceQuery(manual);
            });
        } else {
            const recognition = new SpeechRecognition();
            recognition.continuous = false;
            recognition.interimResults = false;
            // Listen in Hindi / Indian English
            recognition.lang = 'hi-IN';

            voiceBtn.addEventListener('click', () => {
                try {
                    voiceStatus.style.display = 'inline-block';
                    voiceStatus.textContent = 'Listening (बोलिए)...';
                    recognition.start();
                } catch (e) {
                    recognition.stop();
                    voiceStatus.style.display = 'none';
                }
            });

            recognition.onresult = (event) => {
                const speechResult = event.results[0][0].transcript;
                voiceStatus.textContent = `"${speechResult}"`;
                handleVoiceQuery(speechResult);
            };

            recognition.onerror = () => {
                voiceStatus.textContent = 'Could not catch voice. Try again.';
                setTimeout(() => voiceStatus.style.display = 'none', 2500);
            };

            recognition.onend = () => {
                setTimeout(() => voiceStatus.style.display = 'none', 3000);
            };
        }
    }

    function handleVoiceQuery(queryText) {
        fetch('/api/voice-search', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: queryText })
        })
        .then(res => res.json())
        .then(data => {
            if (data.redirect_url) {
                window.location.href = data.redirect_url;
            }
        })
        .catch(err => console.error('Voice search err:', err));
    }

    // 3. Auto-dismiss alerts
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });

    // 4. File input size check
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const file = this.files[0];
            if (file && file.size > 8 * 1024 * 1024) {
                alert('File is too large. Maximum size is 8MB.');
                this.value = '';
            }
        });
    });
});
