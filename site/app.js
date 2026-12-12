'use strict';
const resultText = 'Fixture rehearsal mismatch';
if (typeof document !== 'undefined') document.getElementById('result').textContent = resultText;
if (typeof module !== 'undefined') module.exports = {resultText};
