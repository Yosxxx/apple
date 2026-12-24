// the lineups: file name in assets/lineup, year and model
export interface Phone {
  file: string;
  year: string;
  model: string;
}
const phone = (file: string, model: string): Phone => ({ file, year: file.slice(-4), model });

export const EVERY_YEAR: Phone[] = [
  phone('2007', 'iPhone'),
  phone('2008', 'iPhone 3G'),
  phone('2009', 'iPhone 3GS'),
  phone('2010', 'iPhone 4'),
  phone('2011', 'iPhone 4S'),
  phone('2012', 'iPhone 5'),
  phone('2013', 'iPhone 5s'),
  phone('2014', 'iPhone 6'),
  phone('2015', 'iPhone 6s'),
  phone('2016', 'iPhone 7'),
  phone('2017', 'iPhone X'),
  phone('2018', 'iPhone XS'),
  phone('2019', 'iPhone 11'),
  phone('2020', 'iPhone 12'),
  phone('2021', 'iPhone 13'),
  phone('2022', 'iPhone 14 Pro'),
  phone('2023', 'iPhone 15 Pro'),
  phone('2024', 'iPhone 16'),
  phone('2025', 'iPhone 17'),
  phone('2026', 'iPhone 18 Pro'),
];

// the nine on the landing page
export const HIGHLIGHTS = EVERY_YEAR.filter((p) =>
  ['2007', '2010', '2012', '2014', '2017', '2020', '2022', '2023', '2026'].includes(p.year),
);

export const FAMILIES: { name: string; text: string; phones: Phone[] }[] = [
  {
    name: 'SE',
    text: 'A newer chip in an older body.',
    phones: [phone('se-2016', 'iPhone SE'), phone('se-2020', 'iPhone SE'), phone('se-2022', 'iPhone SE')],
  },
  {
    name: 'e',
    text: 'The simple one, for less.',
    phones: [phone('e-2025', 'iPhone 16e'), phone('e-2026', 'iPhone 17e')],
  },
  {
    name: 'mini',
    text: 'The same phone, made small.',
    phones: [phone('mini-2020', 'iPhone 12 mini'), phone('mini-2021', 'iPhone 13 mini')],
  },
  { name: 'Air', text: 'One camera, 5.6 mm thin.', phones: [phone('air-2025', 'iPhone Air')] },
  {
    name: 'Plus',
    text: 'Bigger screens, up to 6.7 inches.',
    phones: [
      phone('plus-2014', 'iPhone 6 Plus'),
      phone('plus-2015', 'iPhone 6s Plus'),
      phone('plus-2016', 'iPhone 7 Plus'),
      phone('plus-2017', 'iPhone 8 Plus'),
      phone('plus-2022', 'iPhone 14 Plus'),
      phone('plus-2023', 'iPhone 15 Plus'),
      phone('plus-2024', 'iPhone 16 Plus'),
    ],
  },
  { name: 'Duo', text: 'The first that folds.', phones: [phone('duo-2026', 'iPhone Duo')] },
];
