//AI claude is used in a good amount to help with the buble animation and the movement and make the site feel good...


let openBtn = document.querySelector("#open-add-btn");
let closeBtn = document.querySelector("#close-add-btn");
let modal = document.querySelector("#add-modal");
let titleInput = document.querySelector("#new-title");

if (openBtn && modal) {
    openBtn.addEventListener("click", function() {
        modal.hidden = false;
        titleInput.focus();
    });

    closeBtn.addEventListener("click", function() {
        modal.hidden = true;
    });

    modal.addEventListener("click", function(event) {
        if (event.target === modal) {
            modal.hidden = true;
        }
    });

    document.addEventListener("keydown", function(event) {
        if (event.key === "Escape" && !modal.hidden) {
            modal.hidden = true;
        }
    });
}

let board = document.querySelector("#board");
let floating = [];

if (board) {
    let items = board.querySelectorAll(".bubble-item");

    for (let el of items) {
        let maxX = Math.max(0, board.clientWidth - el.offsetWidth);
        let maxY = Math.max(0, board.clientHeight - el.offsetHeight);

        let speedX = (Math.random() - 0.5) * 1.4;
        let speedY = (Math.random() - 0.5) * 1.4;
        if (Math.abs(speedX) < 0.3) speedX = 0.5;
        if (Math.abs(speedY) < 0.3) speedY = -0.5;

        let item = {
            el: el,
            x: Math.random() * maxX,
            y: Math.random() * maxY,
            vx: speedX,
            vy: speedY,
            paused: false
        };

        el.addEventListener("mouseenter", function() {
            item.paused = true;
        });

        el.addEventListener("mouseleave", function() {
            item.paused = false;
        });

        el.style.left = item.x + "px";
        el.style.top = item.y + "px";
        floating.push(item);
    }

    function moveBubbles() {
        let boardW = board.clientWidth;
        let boardH = board.clientHeight;

        for (let item of floating) {
            if (item.paused) {
                continue;
            }

            item.x += item.vx;
            item.y += item.vy;

            let maxX = Math.max(0, boardW - item.el.offsetWidth);
            let maxY = Math.max(0, boardH - item.el.offsetHeight);

            if (item.x <= 0) {
                item.x = 0;
                item.vx = Math.abs(item.vx);
            } else if (item.x >= maxX) {
                item.x = maxX;
                item.vx = -Math.abs(item.vx);
            }

            if (item.y <= 0) {
                item.y = 0;
                item.vy = Math.abs(item.vy);
            } else if (item.y >= maxY) {
                item.y = maxY;
                item.vy = -Math.abs(item.vy);
            }
        }

        for (let i = 0; i < floating.length; i++) {
            for (let j = i + 1; j < floating.length; j++) {
                let a = floating[i];
                let b = floating[j];
                let dx = b.x - a.x;
                let dy = b.y - a.y;
                let dist = Math.hypot(dx, dy);
                let minDist = 142;

                if (dist > 0 && dist < minDist) {
                    let nx = dx / dist;
                    let ny = dy / dist;
                    let push = (minDist - dist) / 2;

                    if (!a.paused) {
                        a.x -= nx * push;
                        a.y -= ny * push;
                    }
                    if (!b.paused) {
                        b.x += nx * push;
                        b.y += ny * push;
                    }

                    let tempVx = a.vx;
                    let tempVy = a.vy;
                    a.vx = b.vx;
                    a.vy = b.vy;
                    b.vx = tempVx;
                    b.vy = tempVy;
                }
            }
        }

        for (let item of floating) {
            item.el.style.left = item.x + "px";
            item.el.style.top = item.y + "px";
        }

        requestAnimationFrame(moveBubbles);
    }

    requestAnimationFrame(moveBubbles);
}

let bubbles = document.querySelectorAll(".bubble");

for (let bubble of bubbles) {
    bubble.addEventListener("click", async function() {
        bubble.disabled = true;
        bubble.classList.add("popping");

        let id = bubble.dataset.taskId;
        let response = await fetch("/pop/" + id, { method: "POST" });

        if (!response.ok) {
            bubble.classList.remove("popping");
            bubble.disabled = false;
            alert("Could not pop that task.");
            return;
        }

        let counts = await response.json();

        setTimeout(function() {
            let itemEl = bubble.closest(".bubble-item");
            floating = floating.filter(function(item) {
                return item.el !== itemEl;
            });
            itemEl.remove();

            document.querySelector("#active-count").textContent = counts.active;
            document.querySelector("#popped-today-count").textContent = counts.popped_today;
            document.querySelector("#total-popped-count").textContent = counts.total_popped;

            if (!document.querySelector(".bubble-item")) {
                document.querySelector("#empty-message").hidden = false;
            }
        }, 240);
    });
}

let deleteForms = document.querySelectorAll(".delete-form");

for (let form of deleteForms) {
    form.addEventListener("submit", function(event) {
        if (!confirm("Delete this task permanently?")) {
            event.preventDefault();
        }
    });
}
