// Stays signed in until you log out. To test two accounts, use a second browser or a private window.
export const getItemAsync = async (k) => localStorage.getItem(k);
export const setItemAsync = async (k, v) => localStorage.setItem(k, v);
export const deleteItemAsync = async (k) => localStorage.removeItem(k);
