(function () {
  "use strict";

  const anchors = {
    "#FFAD42": "Fuzzy Navel",
    "#FFFFFF": "Fresh Primer",
    "#000000": "Black Tie",
    "#2E86AB": "Harbor Current",
    "#6A994E": "Sage Meadow",
  };

  const neutralNames = {
    white: [
      "Linen Cloud",
      "Fresh Primer",
      "Cotton Steam",
      "Porcelain Morning",
      "Milk Glass",
      "Gallery White",
    ],
    pale: [
      "Warm Putty",
      "Soft Stone",
      "Pearl Dust",
      "Linen Fold",
      "Oat Milk",
      "Sunday Paper",
    ],
    mid: [
      "Harbor Fog",
      "Weathered Stone",
      "Silver Thimble",
      "Quiet Concrete",
      "Rain Barrel",
      "Pencil Smudge",
    ],
    deep: [
      "Charcoal Hearth",
      "Storm Shutter",
      "Iron Gate",
      "Slate Apron",
      "Graphite Trail",
      "Smoke Signal",
    ],
    black: [
      "Black Tie",
      "Ink Well",
      "Night Watch",
      "Coal Cellar",
      "Velvet Shadow",
      "Midnight Trim",
    ],
  };

  const colorNames = {
    red: {
      pale: ["Rosewater Veil", "Pink Salt", "Peony Whisper", "Sugar Petal", "First Blush"],
      muted: ["Autumn Barn", "Faded Barn", "Clay Rouge", "Weathered Brick", "Antique Ribbon"],
      classic: ["Cherry Porch", "Apple Basket", "Geranium Pot", "Red Umbrella", "Currant Jam"],
      bright: ["Candy Apple", "Festival Poppy", "Strawberry Stand", "Tomato Tango", "Cherry Spark"],
      deep: ["Brick Hearth", "Cherry Ember", "Merlot Velvet", "Redwood Ember", "Spiced Cherry"],
      dark: ["Oxblood Study", "Garnet Dusk", "Mulled Wine", "Mahogany Door", "Black Cherry"],
    },
    coral: {
      pale: ["Shell Blush", "Peach Slip", "Coral Cloud", "Apricot Veil", "Pink Sand"],
      muted: ["Canyon Clay", "Faded Terra Cotta", "Adobe Blush", "Sunbaked Tile", "Clay Petal"],
      classic: ["Coral Market", "Peach Porch", "Salmon Run", "Guava Slice", "Terra Cotta Pot"],
      bright: ["Coral Cabana", "Guava Pop", "Peach Bonfire", "Sunset Punch", "Watermelon Porch"],
      deep: ["Canyon Ember", "Spiced Coral", "Burnt Peach", "Copper Rose", "Red Clay Road"],
      dark: ["Smoked Paprika", "Clay Chimney", "Cedar Spice", "Canyon Dusk", "Rust Velvet"],
    },
    orange: {
      pale: ["Creamsicle Mist", "Apricot Cream", "Peach Candle", "Marigold Milk", "Soft Sherbet"],
      muted: ["Desert Apricot", "Clay Lantern", "Baked Yam", "Canyon Marmalade", "Harvest Basket"],
      classic: ["Apricot Glow", "Clementine Peel", "Marigold Porch", "Honeyed Pumpkin", "Tangerine Grove"],
      bright: ["Fuzzy Navel", "Apricot Fizz", "Desert Marigold", "Clementine Spark", "Mango Porch"],
      deep: ["Copper Sunset", "Pumpkin Hearth", "Burnt Marmalade", "Autumn Lantern", "Sienna Glow"],
      dark: ["Spiced Copper", "Roasted Pumpkin", "Cinnamon Hearth", "Saddle Leather", "Burnt Sienna"],
    },
    yellow: {
      pale: ["Lemon Chiffon", "Buttercream Light", "Cornsilk Morning", "Vanilla Sun", "Daisy Wash"],
      muted: ["Straw Basket", "Hayloft Honey", "Muted Mustard", "Harvest Grain", "Wicker Shade"],
      classic: ["Honeycomb", "Buttercup Porch", "Daffodil Row", "Golden Hour", "Sunbeam Quilt"],
      bright: ["Canary Song", "Electric Lemon", "Sunflower Pop", "High Noon", "Yellow Slicker"],
      deep: ["Mustard Seed", "Amber Grain", "Goldenrod Field", "Saffron Thread", "Honey Ochre"],
      dark: ["Antique Brass", "Olive Ochre", "Molasses Gold", "Bronze Lantern", "Tobacco Leaf"],
    },
    lime: {
      pale: ["Lime Meringue", "Pistachio Milk", "Pear Sorbet", "Celery Mist", "Cucumber Cream"],
      muted: ["Dried Celery", "Olive Sprig", "Garden Twine", "Mossy Pear", "Soft Lichen"],
      classic: ["Pistachio Shell", "Pear Basket", "Celery Garden", "Lime Zest", "New Leaf"],
      bright: ["Key Lime Kick", "Green Apple Snap", "Fresh Sprout", "Limeade Stand", "Chartreuse Pop"],
      deep: ["Olive Branch", "Avocado Grove", "Moss Lantern", "Fern Shade", "Wasabi Leaf"],
      dark: ["Deep Olive", "Forest Moss", "Green Walnut", "Shadowed Fern", "Herbal Ink"],
    },
    green: {
      pale: ["Mint Whisper", "Sage Milk", "Garden Mist", "Seafoam Linen", "Fern Frost"],
      muted: ["Dried Sage", "Moss Blanket", "Garden Gate", "Willow Bark", "Faded Fern"],
      classic: ["Garden Fern", "Sage Meadow", "Basil Leaf", "Clover Path", "Willow Grove"],
      bright: ["Clover Pop", "Fresh Cut Lawn", "Emerald Market", "Mint Spritz", "Garden Party"],
      deep: ["Pine Study", "Hunter Grove", "Evergreen Trail", "Mossy Porch", "Juniper Shade"],
      dark: ["Black Forest", "Deep Pine", "Rainforest Floor", "Bottle Glass", "Green Ink"],
    },
    teal: {
      pale: ["Sea Glass Mist", "Aqua Linen", "Tidepool Veil", "Spa Steam", "Blue Aloe"],
      muted: ["Weathered Teal", "Patina Porch", "Harbor Mist", "Washed Lagoon", "Sea Glass"],
      classic: ["Lagoon Tile", "Teal Door", "Tidepool Blue", "Aegean Shelf", "Aquarium Glass"],
      bright: ["Poolside Teal", "Tropical Splash", "Aqua Pop", "Lagoon Spark", "Cove Current"],
      deep: ["Deep Lagoon", "Peacock Hall", "Harbor Teal", "Patina Gate", "Stormy Cove"],
      dark: ["Dark Harbor", "Petrol Glass", "Teal Midnight", "Cove Shadow", "Ink Lagoon"],
    },
    blue: {
      pale: ["Harbor Mist", "Sky Wash", "Glacier Mist", "Blue Cotton", "Morning Lake"],
      muted: ["Evening Tide", "Denim Drift", "Rainwashed Blue", "Dusty Harbor", "Lake Reflection"],
      classic: ["Harbor Current", "Blue Willow", "Lake House", "Porcelain Blue", "Blue Door"],
      bright: ["Pool Tile", "Regatta Blue", "Blue Ribbon", "Clear Horizon", "Summer Splash"],
      deep: ["Midnight Harbor", "Naval Jacket", "Ink Blue", "Deep Delft", "Blue Velvet"],
      dark: ["Night Navy", "Black Sapphire", "Deep Sea", "Ink Bottle", "Harbor Night"],
    },
    violet: {
      pale: ["Lavender Steam", "Lilac Milk", "Violet Veil", "Wisteria Wash", "Iris Whisper"],
      muted: ["Dusty Lavender", "Smoked Lilac", "Heather Field", "Mauve Plaster", "Velvet Thistle"],
      classic: ["Lilac Garden", "Iris Hour", "Wisteria Arbor", "Violet Market", "Orchid Room"],
      bright: ["Orchid Pop", "Violet Spark", "Iris Parade", "Grape Soda", "Plum Festival"],
      deep: ["Plum Velvet", "Amethyst Study", "Eggplant Hall", "Blackberry Jam", "Twilight Violet"],
      dark: ["Aubergine Night", "Black Plum", "Purple Ink", "Velvet Dusk", "Midnight Iris"],
    },
    magenta: {
      pale: ["Orchid Mist", "Ballet Slipper", "Pink Tulle", "Petal Steam", "Blush Satin"],
      muted: ["Dusty Mauve", "Vintage Rose", "Faded Peony", "Tea Rose", "Pressed Flower"],
      classic: ["Peony Basket", "Raspberry Cream", "Rose Parade", "Magnolia Bloom", "Berry Blush"],
      bright: ["Raspberry Pop", "Pink Lemonade", "Fuchsia Fizz", "Hot Peony", "Carnival Rose"],
      deep: ["Blackberry Velvet", "Mulberry Wine", "Raspberry Truffle", "Rosewood Dusk", "Damson Jam"],
      dark: ["Black Raspberry", "Merlot Rose", "Mulberry Shadow", "Cabernet Bloom", "Night Peony"],
    },
  };

  function normalizeHex(hex) {
    const cleaned = hex.trim().replace(/^#/, "").toUpperCase();
    if (!/^[0-9A-F]{6}$/.test(cleaned)) {
      throw new Error("Invalid hex color");
    }

    return `#${cleaned}`;
  }

  function hexToRgb(hex) {
    const normalized = normalizeHex(hex);
    return {
      red: parseInt(normalized.slice(1, 3), 16),
      green: parseInt(normalized.slice(3, 5), 16),
      blue: parseInt(normalized.slice(5, 7), 16),
    };
  }

  function rgbToHsl(red, green, blue) {
    const r = red / 255;
    const g = green / 255;
    const b = blue / 255;
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    const delta = max - min;
    const lightness = (max + min) / 2;
    let hue = 0;
    let saturation = 0;

    if (delta !== 0) {
      saturation = delta / (1 - Math.abs(2 * lightness - 1));

      if (max === r) {
        hue = 60 * (((g - b) / delta) % 6);
      } else if (max === g) {
        hue = 60 * ((b - r) / delta + 2);
      } else {
        hue = 60 * ((r - g) / delta + 4);
      }
    }

    if (hue < 0) {
      hue += 360;
    }

    return {
      hue,
      saturation,
      lightness,
      value: max,
    };
  }

  function neutralThreshold(lightness) {
    return lightness < 0.18 || lightness > 0.9 ? 0.18 : 0.12;
  }

  function neutralBucket(lightness) {
    if (lightness > 0.93) return "white";
    if (lightness > 0.72) return "pale";
    if (lightness > 0.38) return "mid";
    if (lightness > 0.12) return "deep";
    return "black";
  }

  function hueFamily(hue) {
    if (hue >= 345 || hue < 12) return "red";
    if (hue < 25) return "coral";
    if (hue < 45) return "orange";
    if (hue < 75) return "yellow";
    if (hue < 100) return "lime";
    if (hue < 160) return "green";
    if (hue < 195) return "teal";
    if (hue < 255) return "blue";
    if (hue < 300) return "violet";
    return "magenta";
  }

  function moodBucket({ saturation, lightness, value }) {
    if (lightness >= 0.78) return "pale";
    if (lightness <= 0.18) return "dark";
    if (lightness <= 0.36) return "deep";
    if (saturation <= 0.34) return "muted";
    if (saturation >= 0.68 && value >= 0.62) return "bright";
    return "classic";
  }

  function hashSeed(text) {
    let hash = 2166136261;

    for (let index = 0; index < text.length; index += 1) {
      hash ^= text.charCodeAt(index);
      hash = Math.imul(hash, 16777619);
    }

    return hash >>> 0;
  }

  function pickName(names, seed) {
    return names[hashSeed(seed) % names.length];
  }

  function getColorTraits(hex) {
    const normalized = normalizeHex(hex);
    const rgb = hexToRgb(normalized);
    const hsl = rgbToHsl(rgb.red, rgb.green, rgb.blue);

    if (hsl.saturation < neutralThreshold(hsl.lightness)) {
      return {
        hex: normalized,
        family: "neutral",
        mood: neutralBucket(hsl.lightness),
        ...rgb,
        ...hsl,
      };
    }

    return {
      hex: normalized,
      family: hueFamily(hsl.hue),
      mood: moodBucket(hsl),
      ...rgb,
      ...hsl,
    };
  }

  function generatePaintName(hex) {
    const traits = getColorTraits(hex);

    if (anchors[traits.hex]) {
      return anchors[traits.hex];
    }

    if (traits.family === "neutral") {
      return pickName(neutralNames[traits.mood], `${traits.hex}:neutral:${traits.mood}`);
    }

    return pickName(colorNames[traits.family][traits.mood], `${traits.hex}:${traits.family}:${traits.mood}`);
  }

  function updateSelectedColor(hex, shouldClearResult) {
    const normalized = normalizeHex(hex);
    const hexValue = document.querySelector("#hexValue");
    const resultName = document.querySelector("#resultName");

    document.documentElement.style.setProperty("--selected-color", normalized);
    hexValue.value = normalized;
    hexValue.textContent = normalized;

    if (shouldClearResult) {
      resultName.textContent = "";
    }
  }

  function wirePage() {
    const colorPicker = document.querySelector("#colorPicker");
    const nameButton = document.querySelector("#nameButton");
    const resultName = document.querySelector("#resultName");

    updateSelectedColor(colorPicker.value, true);

    colorPicker.addEventListener("input", () => {
      updateSelectedColor(colorPicker.value, true);
    });

    nameButton.addEventListener("click", () => {
      resultName.textContent = generatePaintName(colorPicker.value);
    });
  }

  globalThis.paintChipNamer = {
    generatePaintName,
    getColorTraits,
  };

  if (typeof document !== "undefined") {
    document.addEventListener("DOMContentLoaded", wirePage);
  }
})();
