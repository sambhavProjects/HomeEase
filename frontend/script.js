function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    }[character]));
}

const bookingForm = document.getElementById("booking-form");
const resultsDiv = document.getElementById("results");

bookingForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const customerRequest = document.getElementById("customer-request").value;
    const location = document.getElementById("location").value;

    resultsDiv.innerHTML = `
    <div class="loading-message">
        <p>🔍 Finding the best professionals for you...</p>
        <p>Please wait a moment.</p>
    </div>
`;

    try {
        const response = await fetch("/book", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                customer_request: customerRequest,
                location: location,
                conversation_history: [],
                conversation_id: null
            })
        });

        const data = await response.json();

        window.currentConversationId = data.conversation_id;

        console.log("First request conversation ID:", window.currentConversationId);

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong.");
        }

        resultsDiv.innerHTML = `
            <h3>Available Providers</h3>
            <div class="provider-list">
                ${data.providers.map(provider => `
                    <div class="provider-card">
                        <h4>${escapeHTML(provider.name)}</h4>
                        <p>Service: ${escapeHTML(provider.service)}</p>
                        <p>Location: ${escapeHTML(provider.location)}</p>
                        <p>Rating: ⭐ ${provider.rating}/5</p>
                        <p class="provider-price">₹${provider.price}</p>
                        <button class="select-provider-btn"
                            data-provider-id="${provider.id}"
                            data-provider-name="${escapeHTML(provider.name)}">
                            Choose This Provider
                        </button>
                        </div>
                `).join("")}
            </div>
        `;

    } catch (error) {
        resultsDiv.innerHTML = `
            <p>Unable to connect: ${error.message}</p>
        `;
    }
});

resultsDiv.addEventListener("click", async function (event) {
    const button = event.target.closest(".select-provider-btn");

    if (!button) {
        return;
    }

    const providerName = button.dataset.providerName;
    console.log("Conversation ID being sent:", window.currentConversationId);

    resultsDiv.insertAdjacentHTML(
        "beforeend",
        "<p>Requesting booking approval...</p>"
    );

    try {
        const response = await fetch("/book", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                customer_request: "I choose " + providerName,
                location: document.getElementById("location").value,
                conversation_history: [],
                conversation_id: window.currentConversationId
            })
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong.");
        }

        const approval = data.approval_request;
        const provider = approval.provider;

        resultsDiv.innerHTML += `
            <div class="approval-card">
                <h3>Review Your Booking</h3>

                <p><strong>Provider:</strong> ${escapeHTML(provider.name)}</p>
                <p><strong>Service:</strong> ${escapeHTML(approval.service)}</p>
                <p><strong>Location:</strong> ${escapeHTML(approval.location)}</p>
                <p class="provider-price">₹${provider.price}</p>

                <p>${escapeHTML(data.assistant_response)}</p>

                <button id="approve-booking-btn">
                    Approve Booking
                </button>

                <button id="reject-booking-btn">
                    Reject Booking
                </button>
            </div>
        `;

    } catch (error) {
        resultsDiv.innerHTML += `
            <p>Selection failed: ${escapeHTML(error.message)}</p>
        `;
    }
});

resultsDiv.addEventListener("click", async function (event) {
    if (
        event.target.id !== "approve-booking-btn" &&
        event.target.id !== "reject-booking-btn"
    ) {
        return;
    }

    const approved = event.target.id === "approve-booking-btn";

    const message = approved
        ? "Approving your booking..."
        : "Rejecting your booking...";

    resultsDiv.insertAdjacentHTML("beforeend", `<p>${message}</p>`);

    try {
        const response = await fetch("/approve", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                conversation_id: window.currentConversationId,
                approved: approved
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong.");
        }

        resultsDiv.insertAdjacentHTML("beforeend", `
            <div class="approval-result">
                <h3>${approved ? "Booking Approved!" : "Booking Rejected"}</h3>
                <p>${escapeHTML(data.assistant_response || "Your request has been processed.")}</p>
                
            </div>
        `);

    } catch (error) {
        resultsDiv.insertAdjacentHTML("beforeend", `
            <p>Unable to process: ${escapeHTML(error.message)}</p>
        `);
    }
});

function selectService(serviceName) {
    document.querySelectorAll(".service-item").forEach(card => {
    card.classList.remove("selected");
    });

    event.currentTarget.classList.add("selected");

    const requestInput = document.getElementById("customer-request");

    requestInput.value = "I need help with " + serviceName.toLowerCase() + " services.";

    requestInput.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });

    requestInput.focus();
}
document.getElementById("load-bookings-btn").addEventListener("click", async () => {
    const historyDiv = document.getElementById("booking-history-results");

    historyDiv.innerHTML = "<p>Loading your bookings...</p>";

    try {
        const response = await fetch("/bookings");
        const bookings = await response.json();

        if (bookings.length === 0) {
            historyDiv.innerHTML = "<p>No bookings found.</p>";
            return;
        }

        historyDiv.innerHTML = bookings.map(booking => `
            <div class="booking-history-card">
                <h3>${escapeHTML(booking.service_type)}</h3>
                <p><strong>Provider:</strong> ${escapeHTML(booking.provider_name)}</p>
                <p><strong>Location:</strong> ${escapeHTML(booking.location)}</p>
                <p><strong>Price:</strong> ₹${booking.price}</p>
                <p><strong>Status:</strong> ${escapeHTML(booking.status)}</p>
                <p><strong>Booked on:</strong> ${new Date(booking.created_at).toLocaleString()}</p>
                <p><strong>Status:</strong> ${escapeHTML(booking.status)}</p>

                ${booking.status !== "cancelled" && booking.status !== "completed" ? `
                    <button class="cancel-booking-btn" data-booking-id="${booking.id}">
                        Cancel Booking
                    </button>
                ` : ""}
            
                </div>
        `).join("");

    } catch (error) {
        historyDiv.innerHTML = "<p>Unable to load booking history.</p>";
        console.error(error);
    }
});
document.getElementById("booking-history-results").addEventListener("click", async (event) => {
    if (!event.target.classList.contains("cancel-booking-btn")) {
        return;
    }

    const bookingId = event.target.dataset.bookingId;

    if (!confirm("Are you sure you want to cancel this booking?")) {
        return;
    }

    try {
        const response = await fetch(`/cancel-booking/${bookingId}`, {
            method: "POST"
        });

        const data = await response.json();

        if (!response.ok) {
            alert(data.detail || "Unable to cancel booking.");
            return;
        }

        alert("Booking cancelled successfully!");

        document.getElementById("load-bookings-btn").click();

    } catch (error) {
        alert("Something went wrong while cancelling.");
        console.error(error);
    }
});
