const form = document.querySelector("form");
const fields = {
    eField: form.querySelector(".email"),
    pField: form.querySelector(".password"),
};

const inputs = {
    eInput: fields.eField.querySelector("input"),
    pInput: fields.pField.querySelector("input"),
};

form.onsubmit = (e) => {
    e.preventDefault(); // Prevent form submission

    // Reset error states
    Object.values(fields).forEach(field => {
        field.classList.remove("error", "shake");
    });

    // Validate fields
    const validations = [
        { input: inputs.eInput, field: fields.eField, check: checkEmail },
        { input: inputs.pInput, field: fields.pField, check: checkPass },
    ];

    validations.forEach(({ input, field, check }) => {
        if (input.value === "") {
            field.classList.add("shake", "error");
        } else {
            check();
        }
    });

    // Check for errors before redirecting
    if (![...Object.values(fields)].some(field => field.classList.contains("error"))) {
        
        form.submit(); // Redirect if no errors
    }

    // Remove shake class after 500ms
    setTimeout(() => {
        Object.values(fields).forEach(field => {
            field.classList.remove("shake");
        });
    }, 500);
};

// Validation functions
function checkEmail() {
    const pattern = /^[^ ]+@[^ ]+\.[a-z]{2,3}$/;
    if (!inputs.eInput.value.match(pattern)) {
        fields.eField.classList.add("error");
        let errorTxt = fields.eField.querySelector(".error-txt");
        errorTxt.innerText = inputs.eInput.value !== "" ? "Enter a valid email address" : "Email can't be blank";
    } else {
        fields.eField.classList.remove("error");
    }
}

function checkPass() {
    if (inputs.pInput.value === "") {
        fields.pField.classList.add("error");
    } else {
        fields.pField.classList.remove("error");
    }
}

// Call validation functions on input keyup
inputs.eInput.onkeyup = checkEmail;
inputs.pInput.onkeyup = checkPass;

