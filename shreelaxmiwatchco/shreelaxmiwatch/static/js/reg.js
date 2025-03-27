
const form = document.querySelector("form");

const fields = {
    eField: form.querySelector(".email"),
    pField: form.querySelector(".password"),
    uField: form.querySelector(".username"),
    fnField: form.querySelector(".first-name"),
    lnField: form.querySelector(".last-name"),
    cpField: form.querySelector(".confirm-password"),
    addrField: form.querySelector(".address"),
    gField: form.querySelector(".gender"),
    phField: form.querySelector(".phone"),
    stateField: form.querySelector(".state"),
    cityField: form.querySelector(".city"),
    areaField: form.querySelector(".area")
};

const inputs = {
    eInput: fields.eField.querySelector("input"),
    pInput: fields.pField.querySelector("input"),
    uInput: fields.uField.querySelector("input"),
    fnInput: fields.fnField.querySelector("input"),
    lnInput: fields.lnField.querySelector("input"),
    cpInput: fields.cpField.querySelector("input"),
    addrInput: fields.addrField.querySelector("input"),
    phInput: fields.phField.querySelector("input"),
    stateInput: fields.stateField.querySelector("select"),
    cityInput: fields.cityField.querySelector("select"),
    areaInput: fields.areaField.querySelector("select")

};

const stateDropdown = fields.stateField.querySelector("select");
const cityDropdown = fields.cityField.querySelector("select");
const areaDropdown = fields.areaField.querySelector("select");

form.onsubmit = (e) => {
    e.preventDefault(); // Prevent form submission

    // Reset error states
    Object.values(fields).forEach(field => {
        field.classList.remove("error", "shake");
    });

    // Validate fields
    const validations = [
        { input: inputs.fnInput, field: fields.fnField, check: checkFirstName },
        { input: inputs.lnInput, field: fields.lnField, check: checkLastName },
        { input: inputs.eInput, field: fields.eField, check: checkEmail },
        { input: inputs.pInput, field: fields.pField, check: checkPass },
        { input: inputs.uInput, field: fields.uField, check: checkUsername },
        { input: inputs.cpInput, field: fields.cpField, check: checkConfirmPassword },
        { input: inputs.addrInput, field: fields.addrField, check: checkAddress },
        { input: inputs.phInput, field: fields.phField, check: checkPhone },
        { input: stateDropdown, field: stateDropdown.parentElement, check: checkState },
        { input: cityDropdown, field: cityDropdown.parentElement, check: checkCity },
        { input: areaDropdown, field: areaDropdown.parentElement, check: checkArea }
    ];

    validations.forEach(({ input, field, check }) => {
        if (input.value === "") {
            field.classList.add("shake", "error");
        } else {
            check();
        }
    });

    if (!fields.gField.querySelector('input[type="radio"]:checked')) {
        fields.gField.classList.add("shake", "error");
    }

    // Check for errors before submitting
    if (![...Object.values(fields)].some(field => field.classList.contains("error"))) {
       
        form.submit(); // Submit if no errors
    }
    


    
};

// Validation functions
function checkEmail() {
    const pattern = /^[^ ]+@[^ ]+\.[a-z]{2,3}$/;
    if (!inputs.eInput.value.match(pattern)) {
        fields.eField.classList.add("error");
        fields.eField.querySelector(".error-txt").innerText = inputs.eInput.value !== "" ? "Enter a valid email address" : "Email can't be blank";
    } else {
        fields.eField.classList.remove("error");
    }
}

function checkPass() {
    const pattern = /^(?=.*[a-zA-Z])(?=.*\d)(?=.*[\W_]).{7,}$/; // At least 7 characters, with letters, numbers, and special characters
    if (!inputs.pInput.value.match(pattern)) {
        fields.pField.classList.add("error");
        if (inputs.pInput.value === "") {
            fields.pField.querySelector(".error-txt").innerText = "Password can't be blank";
        } else {
            fields.pField.querySelector(".error-txt").innerText = "Password must be at least 7 characters, and include at least one letter, one number, and one special character";
        }
    } else {
        fields.pField.classList.remove("error");
    }
}


function checkUsername() {
    if (inputs.uInput.value === "") {
        fields.uField.classList.add("error");
    } else {
        fields.uField.classList.remove("error");
    }
}

function checkConfirmPassword() {
    if (inputs.cpInput.value !== inputs.pInput.value) {
        fields.cpField.classList.add("error");
        fields.cpField.querySelector(".error-txt").innerText = "Passwords do not match";
    } else {
        fields.cpField.classList.remove("error");
    }
}

function checkAddress() {
    if (inputs.addrInput.value === "") {
        fields.addrField.classList.add("error");
    } else {
        fields.addrField.classList.remove("error");
    }
}

function checkFirstName() {
    if (inputs.fnInput.value === "") {
        fields.fnField.classList.add("error");
    } else {
        fields.fnField.classList.remove("error");
    }
}

function checkLastName() {
    if (inputs.lnInput.value === "") {
        fields.lnField.classList.add("error");
    } else {
        fields.lnField.classList.remove("error");
    }
}

function checkPhone() {
    const pattern = /^\d{10}$/; // Adjust pattern as needed
    if (!inputs.phInput.value.match(pattern)) {
        fields.phField.classList.add("error");
        fields.phField.querySelector(".error-txt").innerText = inputs.phInput.value !== "" ? "Enter a valid phone number" : "Phone number can't be blank";
    } else {
        fields.phField.classList.remove("error");
    }
}

function checkState() {
    if (!stateDropdown.value) {
        stateDropdown.parentElement.classList.add("error");
        stateDropdown.parentElement.querySelector(".error-txt").innerText = "State can't be blank";
    } else {
        stateDropdown.parentElement.classList.remove("error");
    }
}

function checkCity() {
    if (!cityDropdown.value) {
        cityDropdown.parentElement.classList.add("error");
        cityDropdown.parentElement.querySelector(".error-txt").innerText = "City can't be blank";
    } else {
        cityDropdown.parentElement.classList.remove("error");
    }
}

function checkArea() {
    if (!areaDropdown.value) {
        areaDropdown.parentElement.classList.add("error");
        areaDropdown.parentElement.querySelector(".error-txt").innerText = "Area can't be blank";
    } else {
        areaDropdown.parentElement.classList.remove("error");
    }
}