% Minimal language adapter demonstration, not a university assignment.
x = [0 2]; y = [1 5]; xq = 1;
v = interp1(x, y, xq);
assert(abs(v - 3) < 1e-12);
fprintf('Interpolacion lineal en x=1: %.1f\n', v);
fprintf('Verificacion: el punto medio tiene ordenada 3.0\n');
if exist('evidencias/datos', 'dir') ~= 7, mkdir('evidencias/datos'); endif
fid = fopen('evidencias/datos/resultado.json', 'w');
fprintf(fid, '{"x":1,"value":%.1f}\n', v);
fclose(fid);
