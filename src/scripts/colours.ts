// Choosing a colour: its name appears below the dots, and the product in the same [data-coloured] part hears of it (products.ts)
for (const picker of document.querySelectorAll<HTMLElement>('[data-colours]')) {
  const part = picker.closest<HTMLElement>('[data-coloured]')!;
  picker.addEventListener('change', (event) => {
    const { value, dataset } = event.target as HTMLInputElement;
    picker.querySelector('[data-chosen]')!.textContent = value;
    part.dataset.finish = dataset.finish!;
    part.dispatchEvent(new Event('colour'));
  });
}
