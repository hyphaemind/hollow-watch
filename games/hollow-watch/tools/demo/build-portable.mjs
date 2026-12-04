// Build the actual recorded game as a standalone HTML. Usage: node build-portable.mjs SOURCE OUTPUT
import {pathToFileURL} from 'node:url';
import path from 'node:path';
import {mkdir,readFile,writeFile,readdir,copyFile} from 'node:fs/promises';
const root=path.resolve(process.argv[2]), output=path.resolve(process.argv[3]), buildDir=path.join(output,'compiled'), pkg=path.join(output,'package');
const {build}=await import(pathToFileURL(path.join(root,'node_modules/vite/dist/node/index.js')));
await mkdir(pkg,{recursive:true});
await build({root,configFile:path.join(root,'vite.config.mjs'), mode:'preview-public',plugins:[{name:'offline-materials-only',enforce:'pre',transform(code,id){
 // CC0 review maps live only on a separate dev server. Do not probe for them in a standalone archive.
 if(id.replaceAll('\\','/').endsWith('/main.mjs'))return code.replace('look = await loadMaterials().catch(() => null);','look = null; // standalone archive: no external CC0 pack');
}}],build:{outDir:buildDir,modulePreload:false,cssCodeSplit:false,license:true,rolldownOptions:{output:{codeSplitting:false}}}});
let page=await readFile(path.join(buildDir,'index.html'),'utf8'); const names=await readdir(path.join(buildDir,'assets')); const one=ext=>{const a=names.filter(n=>n.endsWith(ext)); if(a.length!==1)throw Error(`Wanted one ${ext}, found ${a}`); return a[0]};
const js=await readFile(path.join(buildDir,'assets',one('.js')),'utf8'), css=await readFile(path.join(buildDir,'assets',one('.css')),'utf8');
if(!/<script\b[^>]*\bsrc=/i.test(page)||!/<link\b[^>]*rel="stylesheet"/i.test(page))throw Error('Unexpected Vite HTML');
page=page.replace(/<script\b[^>]*\bsrc="[^"]+"[^>]*><\/script>/i,()=>'<script type="module">'+js.replace(/<\/script/ig,'<\\/script')+'</script>').replace(/<link\b[^>]*rel="stylesheet"[^>]*>/i,()=>'<style>'+css+'</style>');
await writeFile(path.join(pkg,'Hollow Watch.html'),page);
await copyFile(path.join(root,'node_modules/three/LICENSE'),path.join(pkg,'THREE-LICENSE.txt'));
await copyFile(path.join(buildDir,'.vite/license.md'),path.join(pkg,'BUNDLED-LICENSES.md'));
await writeFile(path.join(pkg,'LEEME.txt'),'HOLLOW WATCH — DEMO LOCAL DE RONDAS GRABADAS\r\n\r\nExtrae todo el ZIP y abre Hollow Watch.html en Edge o Chrome con WebGL 2. No requiere servidor, internet ni instalación. Elige una ronda en el selector y pulsa Spin. El cuadro en la pared reacciona a los impactos registrados. Puedes saltar el conteo y cerrar el resultado.\r\n\r\nPrototipo local con rondas grabadas. No hay cartera, apuestas reales, tiradas aleatorias ni fondos. Incluye únicamente los escenarios enumerados en el selector. La demo usa la escena 3D local, sin el paquete de texturas del estudio.\r\n');
console.log('PACKAGED',pkg,await readdir(pkg));
