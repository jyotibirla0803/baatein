// Per tab, so a caller and a host can be tested side by side.
export const getItemAsync = async (k) => sessionStorage.getItem(k);
export const setItemAsync = async (k, v) => sessionStorage.setItem(k, v);
export const deleteItemAsync = async (k) => sessionStorage.removeItem(k);
