// Handles quiz pagination and countdown timer.
document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("quizForm");
    if (!form) {
        return;
    }

    const questions = Array.from(document.querySelectorAll(".question-card"));
    const prevBtn = document.getElementById("prevBtn");
    const nextBtn = document.getElementById("nextBtn");
    const submitBtn = document.getElementById("submitBtn");
    const timeElement = document.getElementById("timeRemaining");

    let currentIndex = 0;

    function updateQuestionView() {
        questions.forEach((question, index) => {
            question.classList.toggle("active", index === currentIndex);
        });

        prevBtn.disabled = currentIndex === 0;
        nextBtn.style.display = currentIndex === questions.length - 1 ? "none" : "inline-block";
        submitBtn.style.display = currentIndex === questions.length - 1 ? "inline-block" : "none";
    }

    prevBtn.addEventListener("click", () => {
        if (currentIndex > 0) {
            currentIndex -= 1;
            updateQuestionView();
        }
    });

    nextBtn.addEventListener("click", () => {
        if (currentIndex < questions.length - 1) {
            currentIndex += 1;
            updateQuestionView();
        }
    });

    updateQuestionView();

    // Timer countdown in minutes.
    const minutes = parseInt(timeElement?.dataset.minutes || "0", 10);
    let remainingSeconds = minutes * 60;

    function renderTime() {
        const mm = String(Math.floor(remainingSeconds / 60)).padStart(2, "0");
        const ss = String(remainingSeconds % 60).padStart(2, "0");
        timeElement.textContent = `${mm}:${ss}`;
    }

    renderTime();

    const timer = setInterval(() => {
        remainingSeconds -= 1;
        renderTime();

        if (remainingSeconds <= 0) {
            clearInterval(timer);
            alert("Time is up! Quiz will be submitted automatically.");
            form.submit();
        }
    }, 1000);
});
