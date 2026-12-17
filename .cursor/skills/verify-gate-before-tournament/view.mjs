export const title = "GATE or Open Tournament";

export const state = (v) => {
  if (v.now === 0) return "Start of the tournament slot";
  if (v.now === 7199) return "Last second of the tournament slot";
  return "Inside the tournament slot";
};

export const step = (action) => {
  if (action === "Tick" || action === "Rest") return "one second passes";
  return null;
};

export const group = (v) => (v.now < 1680 ? "Sign-up open" : "Sign-up closed");

export const colors = {
  "Sign-up open": "teal",
  "Sign-up closed": "orange",
};
