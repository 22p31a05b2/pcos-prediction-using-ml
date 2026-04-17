function updateProgress() {
    const form = document.querySelector("form");
    const inputs = form.querySelectorAll("input, select");
    let filled = 0;

    inputs.forEach(input => {
        if (input.value.trim() !== "") {
            filled++;
        }
    });

    const percent = (filled / inputs.length) * 100;
    const bar = document.getElementById("progressBar");
    bar.style.width = percent + "%";
}
