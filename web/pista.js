// La carrera de la recreativa: tu contra el fantasma de tu record.
'use strict';

function moveRunners(me, rival, face) {
  setMascot($('runner'), face);
  setMascot($('rival'), 'happy');
  $('rival-lane').hidden = rival === null;
  $('runner').style.setProperty('--at', me);
  $('rival').style.setProperty('--at', rival ?? 0);
}
