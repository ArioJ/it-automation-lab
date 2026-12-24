const resultBox = document.getElementById("result");

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  resultBox.textContent = JSON.stringify(data, null, 2);
}

document.getElementById("create-user-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  await postJson("/api/create-user", {
    user_principal_name: form.user_principal_name.value,
    display_name: form.display_name.value,
    employee_id: form.employee_id.value,
    department: form.department.value,
    dry_run: !form.apply.checked,
  });
});

document.getElementById("assign-group-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  await postJson("/api/assign-group", {
    user_principal_name: form.user_principal_name.value,
    group_name: form.group_name.value,
    dry_run: !form.apply.checked,
  });
});

document.getElementById("check-devices-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  await postJson("/api/check-devices", {
    user_principal_name: form.user_principal_name.value,
  });
});
