function filterParam(key, value) {
  const url = new URL(window.location.href);
  url.searchParams.set(key, value);
  window.location.href = url.toString();
}

function addMonths(dateString, months) {
  if (!dateString) return "";
  const d = new Date(dateString + "T00:00:00");
  const original = d.getDate();
  d.setMonth(d.getMonth() + months);
  if (d.getDate() !== original) d.setDate(0);
  return d.toISOString().slice(0,10);
}

function nextDueDate(startDate, paidDate, months) {
  const anchor = paidDate || startDate;
  const shifted = new Date(anchor + "T00:00:00");
  const startDay = new Date(startDate + "T00:00:00").getDate();
  shifted.setDate(1);
  shifted.setMonth(shifted.getMonth() + months);
  const lastDay = new Date(shifted.getFullYear(), shifted.getMonth() + 1, 0).getDate();
  shifted.setDate(Math.min(startDay, lastDay));
  return shifted.toISOString().slice(0,10);
}

function updateDueDate() {
  const paid = document.getElementById("last_paid_date");
  const start = document.getElementById("start_date");
  const freq = document.getElementById("frequency");
  const due = document.getElementById("next_due_date");
  if (!freq || !due) return;
  const months = {"Monthly":1,"Quarterly":3,"Half-Yearly":6,"Yearly":12}[freq.value];
  if (!months || !start?.value) return;
  due.value = nextDueDate(start.value, paid?.value, months);
}
document.addEventListener("DOMContentLoaded", () => {
  ["last_paid_date","start_date","frequency"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", updateDueDate);
  });
  updateDueDate();
});
