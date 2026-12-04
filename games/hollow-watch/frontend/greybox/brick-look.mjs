import * as T from 'three';
import { bounds, center } from './layout.mjs';

const phases = {
	base: {sky:'#294e55', mist:'#24494e', moon:'#8bc9c8', night:'#1b3036', amber:'#ffb26c', roof:'#16282d', exposure:1.08},
	night: {sky:'#433253', mist:'#3a2a50', moon:'#c5a2e6', night:'#211d35', amber:'#f8bb91', roof:'#251d36', exposure:1.06},
	boss: {sky:'#542e39', mist:'#492631', moon:'#e19a90', night:'#322028', amber:'#ef8c68', roof:'#291924', exposure:1.04},
};
export const lookGrade = n => Object.hasOwn(phases, n) ? n : 'base';
const mix = (a,b,t) => a.map((n,i) => n + (b[i]-n)*t);
const basic = (color, opts={}) => new T.MeshBasicMaterial({color, side:T.DoubleSide, ...opts});
const pbr = (color, opts={}) => new T.MeshStandardMaterial({color, side:T.DoubleSide, ...opts});

function seeded(seed) {
	return () => {
		seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5;
		return (seed >>> 0) / 4294967296;
	};
}
function tile(size, paint, repeat = false) {
	const canvas = document.createElement('canvas');
	canvas.width = canvas.height = size;
	paint(canvas.getContext('2d'), size);
	const texture = new T.CanvasTexture(canvas);
	texture.colorSpace = T.SRGBColorSpace;
	if (repeat) texture.wrapS = texture.wrapT = T.RepeatWrapping;
	texture.anisotropy = 4;
	return texture;
}
function masonry(stone) {
	return tile(512, (ctx, n) => {
		const rnd=seeded(stone ? 28137 : 70761);
		const rows=stone?8:16, cols=stone?5:8, h=n/rows, w=n/cols;
		ctx.fillStyle=stone?'#2a3435':'#302927'; ctx.fillRect(0,0,n,n);
		for (let r=0;r<rows;r++) for (let c=-1;c<cols;c++) {
			const x=(c+(r%2)*.5)*w, y=r*h, t=rnd(), inset=stone?3:2;
			const face=ctx.createLinearGradient(0,y,0,y+h);
			face.addColorStop(0,stone?`hsl(178 9% ${43+t*14}%)`:`hsl(${12+t*8} 31% ${47+t*10}%)`);
			face.addColorStop(.27,stone?`hsl(181 10% ${29+t*12}%)`:`hsl(${10+t*9} 30% ${32+t*9}%)`);
			face.addColorStop(1,stone?`hsl(185 12% ${20+t*10}%)`:`hsl(${10+t*8} 25% ${23+t*9}%)`);
			ctx.beginPath();
			ctx.moveTo(x+inset,y+inset+1); ctx.lineTo(x+w-inset-2,y+inset);
			ctx.lineTo(x+w-inset,y+h-inset-1); ctx.lineTo(x+inset+3,y+h-inset); ctx.closePath();
			ctx.fillStyle=face; ctx.fill();
		}
		for (let i=0;i<8600;i++) {
			const x=rnd()*n,y=rnd()*n,t=rnd();
			ctx.fillStyle=t>.53?'#e5d3b51d':'#17262b30'; ctx.fillRect(x,y,.8+t*2,.5+t*1.1);
		}
	},true);
}
function cobbles() {
	return tile(512, (ctx,n) => {
		const rnd=seeded(71799), w=64, h=64;
		ctx.fillStyle='#141e21'; ctx.fillRect(0,0,n,n);
		for (let r=0;r<8;r++) for(let c=-1;c<8;c++) {
			const x=c*w+(r%2)*29, y=r*h, t=rnd();
			const face=ctx.createLinearGradient(x,y,x+w*.5,y+h);
			face.addColorStop(0,`hsl(181 15% ${44+t*12}%)`);
			face.addColorStop(.18,`hsl(182 14% ${29+t*16}%)`);
			face.addColorStop(.75,`hsl(188 14% ${20+t*13}%)`);
			face.addColorStop(1,'#18252a');
			ctx.beginPath(); ctx.moveTo(x+8,y+3); ctx.lineTo(x+w-12,y+4); ctx.lineTo(x+w-3,y+20);
			ctx.lineTo(x+w-5,y+h-9);ctx.lineTo(x+w-14,y+h-5);ctx.lineTo(x+10,y+h-4);
			ctx.lineTo(x+4,y+h-13);ctx.lineTo(x+4,y+14);ctx.closePath(); ctx.fillStyle=face;ctx.fill();
		}
		for(let i=0;i<1400;i++){ctx.fillStyle='#b0dadd22';ctx.fillRect(rnd()*n,rnd()*n,1+rnd()*3,1);}
	},true);
}
function wood() {
	return tile(256, (ctx,n) => {
		const r=seeded(58923); ctx.fillStyle='#282d2a';ctx.fillRect(0,0,n,n);
		for(let x=0;x<n;x+=32){
			ctx.fillStyle=`hsl(${24+r()*13} 26% ${25+r()*12}%)`;ctx.fillRect(x+1,0,30,n);
			ctx.fillStyle='#d1aa7538';ctx.fillRect(x+1,0,2,n);
		}
		for(let i=0;i<900;i++){ctx.fillStyle=i%2?'#d2ab751a':'#121d2080';ctx.fillRect(r()*n,r()*n,1,2+r()*21);}
		for (const yy of [15,n-22]) {ctx.fillStyle='#35352e';ctx.fillRect(0,yy,n,8);ctx.fillStyle='#d1aa7555';ctx.fillRect(0,yy,n,1);}
	},true);
}
function glaze() {
	return tile(128,(c,n)=>{
		const r=seeded(85467);
		c.scale(n,n);
		const g=c.createRadialGradient(.5,.5,0,.5,.5,.50);
		g.addColorStop(0,'#ffdb9b7d');g.addColorStop(.35,'#e9a4644a');g.addColorStop(.8,'#e99c3d10');g.addColorStop(1,'#e99c3d00');
		c.fillStyle=g;c.fillRect(0,0,1,1);
		for(let i=0;i<32;i++){const x=.1+r()*.8,y=.23+r()*.54;c.fillStyle='#28241d22';c.fillRect(x,y,r()*.16,.01+r()*.014);}
	});
}
function uvMap(mesh, uv) {
	const a=mesh.geometry.getAttribute('position'), point=new T.Vector3();
	const values=[];
	for(let i=0;i<a.count;i++) values.push(...uv(point.fromBufferAttribute(a,i)));
	mesh.geometry.setAttribute('uv',new T.Float32BufferAttribute(values,2));
	mesh.geometry.computeVertexNormals();
}
function addLayer(root, cast, polygons, material, label) {
	const pos=[],idx=[],uv=[];
	for (const poly of polygons) {
		const k=pos.length/3;
		for (const p of poly) pos.push(...cast(p).toArray());
		for (let i=1;i<poly.length-1;i++) idx.push(k,k+i,k+i+1);
		uv.push(...(poly.length === 4 ? [0,1,1,1,1,0,0,0] : Array(poly.length*2).fill(0)));
	}
	const geo=new T.BufferGeometry();
	geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setIndex(idx);
	geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.computeVertexNormals();
	const obj=new T.Mesh(geo,material);obj.name=label;root.add(obj);return obj;
}
const rect=(l,t,r,b)=>[[l,t],[r,t],[r,b],[l,b]];
function ring(q,factor) {
	const o=center(q);const outer=q.map(p=>mix(o,p,factor));
	return q.map((p,i)=>[outer[i],outer[(i+1)%4],q[(i+1)%4],p]);
}
export function brickLook(renderer, {grade='base', tone='agx'}={}) {
	const gradeName=lookGrade(grade), base=phases[gradeName];
	renderer.outputColorSpace=T.SRGBColorSpace;
	renderer.toneMapping=tone==='aces'?T.ACESFilmicToneMapping:T.AgXToneMapping;
	return { label: `${gradeName} / ${tone==='aces'?'ACES':'AgX'}`, decorate({f,scene,street,walls,floor,cellMeshes,hero}) {
		const group=new T.Group(); group.name='geo_brick_inn_lookdev';street.add(group);
		const textures=[masonry(false),masonry(true),cobbles(),wood(),glaze()];
		const [brick, stone, road, timber, pool]=textures;
		const target=(wall,q,lift=.006)=>f.surface(wall,q).lerp(f.camera.position,lift);
		const wallMats={front:pbr('#dbc4b4',{map:brick,roughness:.92}),left:pbr('#b3c3bd',{map:stone,roughness:.9}),right:pbr('#c3b5a4',{map:brick,roughness:.92})};
		const dark=pbr('#203237',{roughness:.86});
		const trim=pbr('#67736c',{roughness:.78});
		const sills=pbr('#505851',{roughness:.82});
		const shutter=basic('#bec7bd',{map:timber});
		const streetMat=basic('#c6d8ce',{map:road,depthTest:false,depthWrite:false});
		for(const [name,obj] of Object.entries(walls)) {
			const corner=f.surface(name,f.walls[name][0]);
			const axis=f.surface(name,f.walls[name][1]).sub(corner).setY(0).normalize();
			const scale=name==='left'?2.4:1.65;
			uvMap(obj,p=>[p.clone().sub(corner).dot(axis)/scale,(p.y-corner.y)/(scale*.78)]);
			obj.userData.lookdevOriginal=obj.material;obj.material=wallMats[name];
			const [a,b,c,d]=f.walls[name];
			const band=(z,h)=>[mix(a,d,z),mix(b,c,z),mix(b,c,z+h),mix(a,d,z+h)];
			addLayer(group,p=>target(name,p),[band(.031,.018),band(.93,.032)],sills,`geo_${name}_stringcourses`);
			const rows=f.anchors.filter(k=>k.wall===name);
			addLayer(group,p=>target(name,p,.008),rows.flatMap(k=>ring(k.opening,1.12)),trim,`geo_${name}_reveal_casings`);
			const lips=rows.flatMap(k=>{
				const [lt,rt,rb,lb]=k.opening, w=Math.abs(rt[0]-lt[0]);
				const slab=(a,b,offset,t)=>[[a[0]-w*.07,a[1]+offset],[b[0]+w*.07,b[1]+offset],[b[0]+w*.07,b[1]+offset+t],[a[0]-w*.07,a[1]+offset+t]];
				return [slab(lt,rt,-.013,.007),slab(lb,rb,.008,.007)];
			});
			addLayer(group,p=>target(name,p,.01),lips,sills,`geo_${name}_sills_lintels`);
		}
		for(const obj of floor) {
			uvMap(obj,p=>[p.x/1.85,p.z/1.85]);obj.userData.lookdevOriginal=obj.material;obj.material=streetMat;
		}
		for (const cell of cellMeshes) {
			const leaf=cell.root.children[0];
			const uv=[0,1,1,1,1,0,0,0];
			leaf.geometry.setAttribute('uv',new T.Float32BufferAttribute(uv,2));leaf.material=shutter;
		}
		const [l,t,r]=bounds(f.walls.front), w=r-l;
		const roofY=t-(f.mode==='16x9'?.062:.075);
		const gable=[[[l-.014,t+.004],[l+.045*w,roofY],[l+.36*w,roofY-.018],[r-.06*w,roofY],[r+.014,t+.004]]];
		addLayer(group,p=>target('front',p,.012),gable,dark,'geo_inn_gable');
		const roofCaps=[rect(l+.10*w,roofY-.028,l+.155*w,roofY+.018),rect(r-.15*w,roofY-.035,r-.09*w,roofY+.023)];
		addLayer(group,p=>target('front',p),roofCaps,dark,'geo_inn_chimneys');
		addLayer(group,p=>target('front',p,.012),[rect(l+.13*w,t+.011,r-.13*w,t+.019)],trim,'geo_inn_cornice');
		const drainY=f.spec.front.facade[3];
		addLayer(group,p=>target('front',p,.016),[rect(l+.004,t+.031,l+.009,drainY-.015),
			rect(r-.009,t+.047,r-.004,drainY-.018)],dark,'geo_inn_drainpipes');
		const skyline=seeded(8972);
		const silhouettes=[];
		for(let i=0;i<16;i++){
			const x=-.10+i*.075,w=.06+skyline()*.055,t=.018+skyline()*(f.mode==='9x16'?.16:.115);
			silhouettes.push([[x,.58],[x,t+.035],[x+w*.5,t],[x+w,t+.048],[x+w,.58]]);
			if(i%3===0) silhouettes.push(rect(x+w*.62,t-.024,x+w*.78,t+.045));
		}
		const back=basic('#263f45');
		// Keep the distant silhouettes behind the greybox's depthless floor.
		addLayer(group,p=>f.cast(p,26),silhouettes,back,'geo_harbor_silhouette').renderOrder=-11;
		const reflection=basic('#ffc486',{map:pool,transparent:true,opacity:.62,depthWrite:false,depthTest:false});
		const horizon=f.spec.horizon_y;
		const wet=addLayer(group,p=>f.cast(p,10),[rect(.36,horizon+.10,.51,horizon+.29),rect(.59,horizon+.105,.74,horizon+.29)],reflection,'geo_wet_lamp_reflections');
		wet.renderOrder=-8;
		const moon=new T.DirectionalLight(base.moon,2.25);
		moon.position.copy(f.cast([.58,.09],5));moon.name='lookdev_moon_key';
		const oldAmbient=scene.children.find(obj=>obj.isHemisphereLight);
		oldAmbient.intensity=1.12;scene.add(moon);
		const lights=[];
		const lampY=(f.spec.front.rows[1][1]+f.spec.front.rows[2][0])*.5;
		for (const [x,y] of [[l+.012,lampY],[r-.012,lampY]]) {
			const a=f.surface('front',[x,y]);
			const lamp=new T.PointLight(base.amber,26,4.5,1.65);lamp.position.copy(a).lerp(f.camera.position,.07);
			lamp.name='lookdev_wall_lantern';scene.add(lamp);lights.push(lamp);
			const metal=rect(x-.006,y-.014,x+.006,y+.016);
			const glass=basic('#ffb361',{toneMapped:false});
			addLayer(group,p=>target('front',p,.037),[metal],dark,'geo_lantern_bracket');
			addLayer(group,p=>target('front',p,.042),[rect(x-.003,y-.008,x+.003,y+.010)],glass,'geo_lantern_glass');
		}
		const rim=new T.DirectionalLight(base.moon,1.5);rim.position.copy(f.cast([.20,.16],16));scene.add(rim);
		const fog=new T.FogExp2(base.mist,.044);scene.fog=fog;
		const skyTex=tile(512,(ctx,n)=>{
			const v=ctx.createLinearGradient(0,0,0,n);
			v.addColorStop(0,base.night);v.addColorStop(.44,base.sky);v.addColorStop(1,'#0c171b');ctx.fillStyle=v;ctx.fillRect(0,0,n,n);
			const cloud=ctx.createRadialGradient(n*.61,n*.31,8,n*.58,n*.35,n*.55);
			cloud.addColorStop(0,`${base.moon}8c`);cloud.addColorStop(.49,`${base.moon}20`);cloud.addColorStop(1,`${base.moon}00`);
			ctx.fillStyle=cloud;ctx.fillRect(0,0,n,n);
		});
		scene.background=skyTex;textures.push(skyTex);
		const former=hero.children.map(c=>c.material.color.clone());
		hero.children.forEach((c,i)=>c.material.color.copy(former[i]).lerp(new T.Color(i===3?'#2b2525':'#26363e'),.68));
		return {
			stage: gradeName,
			pose(state) {
				const g=state.boss&&gradeName==='base'?phases.boss:base;
				fog.color.set(g.mist);moon.color.set(g.moon);rim.color.set(g.moon);
				oldAmbient.color.set(g.moon);oldAmbient.groundColor.set(g.night);
				for(const lamp of lights) lamp.color.set(g.amber);
				back.color.set(g.roof);

				streetMat.color.set(g===phases.boss?'#af9696':g===phases.night?'#a49bb2':'#afc3b9');
				renderer.toneMappingExposure=g.exposure;
			},
			dispose() {
				for(const obj of [...Object.values(walls),...floor]) obj.userData.lookdevOriginal?.dispose();
				for(const texture of textures) texture.dispose();
			},
		};
	}};
}
