/** Clean-main Floor 22 replay slice; explicitly not a complete game runtime. */
export const SOURCE = Object.freeze({
  swf_sha256: "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9",
  actionscript_sha256: "2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c",
  renderer_actionscript_sha256: "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034"
});
const DELTAS = {1:[0,-1],2:[0,1],3:[-1,0],4:[1,0]};
const EXPECTED_FLOORS = Array.from({length:27},(_,n)=>String(n).padStart(2,"0"));

const EXPECTED_FLOORS_SHA256 = "338106b71f6b10859195dcc5847672f33aa386b9aee33fe5b493fccdc6e670bc";
function sha256Ascii(message) {
  const prime = n => { for (let d=2; d*d<=n; d++) if (n%d===0) return false; return n>1; };
  const K=[]; for(let n=2,c=0;c<64;n++) if(prime(n)) K[c++]=Math.floor((Math.cbrt(n)%1)*0x100000000)>>>0;
  let H=[]; for(let n=2,c=0;c<8;n++) if(prime(n)) H[c++]=Math.floor((Math.sqrt(n)%1)*0x100000000)>>>0;
  const bytes=Array.from(message,ch=>{const n=ch.charCodeAt(0);if(n>127)throw new Error("canonical floor JSON must be ASCII");return n;});
  const bitLength=bytes.length*8; bytes.push(0x80); while(bytes.length%64!==56)bytes.push(0);
  for(let i=7;i>=0;i--)bytes.push(i<4?(bitLength>>>(i*8))&255:0);
  const rotr=(x,n)=>(x>>>n)|(x<<(32-n));
  for(let off=0;off<bytes.length;off+=64){
    const w=Array(64);
    for(let i=0;i<16;i++)w[i]=((bytes[off+4*i]<<24)|(bytes[off+4*i+1]<<16)|(bytes[off+4*i+2]<<8)|bytes[off+4*i+3])>>>0;
    for(let i=16;i<64;i++){const x=w[i-15],y=w[i-2];w[i]=(w[i-16]+(rotr(x,7)^rotr(x,18)^(x>>>3))+w[i-7]+(rotr(y,17)^rotr(y,19)^(y>>>10)))>>>0;}
    let [a,b,c,d,e,f,g,h]=H;
    for(let i=0;i<64;i++){const t1=(h+(rotr(e,6)^rotr(e,11)^rotr(e,25))+((e&f)^(~e&g))+K[i]+w[i])>>>0;const t2=((rotr(a,2)^rotr(a,13)^rotr(a,22))+((a&b)^(a&c)^(b&c)))>>>0;h=g;g=f;f=e;e=(d+t1)>>>0;d=c;c=b;b=a;a=(t1+t2)>>>0;}
    H=H.map((v,i)=>(v+[a,b,c,d,e,f,g,h][i])>>>0);
  }
  return H.map(v=>v.toString(16).padStart(8,"0")).join("");
}
function canonicalFloorsSha256(floors) {
  const canonical="{" + Object.keys(floors).sort().map(key=>JSON.stringify(key)+":"+JSON.stringify(floors[key])).join(",") + "}";
  return sha256Ascii(canonical);
}
export function validatePayload(payload) {
  if(payload?.schema_version!==1 || !payload.floors || typeof payload.floors!=="object" || Array.isArray(payload.floors))
    throw new Error("unsupported original floor payload schema");
  const keys=Object.keys(payload.floors);
  if(keys.length!==EXPECTED_FLOORS.length || EXPECTED_FLOORS.some(id=>!Object.hasOwn(payload.floors,id)))
    throw new Error("expected original floors 00 through 26 exactly");
  for(const [id,grid] of Object.entries(payload.floors)) {
    if(!Array.isArray(grid)||grid.length!==11) throw new Error("floor "+id+" must contain 11 rows");
    if(grid.some(line=>!Array.isArray(line)||line.length!==11)) throw new Error("floor "+id+" must be an 11x11 grid");
    if(grid.some(line=>line.some(tile=>(!Number.isSafeInteger(tile) || tile < 0))) )
      throw new Error("floor "+id+" contains an invalid tile integer");
  }
  const actualFloorsSha256 = canonicalFloorsSha256(payload.floors);
  if(actualFloorsSha256!==EXPECTED_FLOORS_SHA256)
    throw new Error("original floor content digest mismatch: expected "+EXPECTED_FLOORS_SHA256+" got "+actualFloorsSha256);
  const source=payload.source;
  if(!source || Object.entries(SOURCE).some(([k,v])=>source[k]!==v))
    throw new Error("original SWF/ActionScript provenance mismatch");
  return payload;
}
export class FloorReplay {
  constructor(payload,floorId,row,col) {
    validatePayload(payload);
    if(typeof floorId!=="string" || !Object.hasOwn(payload.floors,floorId)) throw new Error("unknown original floor");
    const grid=structuredClone(payload.floors[floorId]);
    if(!Number.isInteger(row)||!Number.isInteger(col)||row<0||row>10||col<0||col>10) throw new Error("invalid replay coordinate");
    this.floorId=floorId; this.grid=grid; this.row=row; this.col=col; this.money=0;
  }
  step(arrowId) {
    if(!Number.isInteger(arrowId)||!Object.hasOwn(DELTAS,arrowId)) throw new Error("Flash arrow ID must be 1..4");
    const [dr,dc]=DELTAS[arrowId],nr=this.row+dr,nc=this.col+dc;
    if(nr<0||nr>10||nc<0||nc>10) return {event:"boundary",row:this.row,col:this.col,money:this.money};
    const tile=this.grid[nr][nc]; let event;
    if(tile===39) {
      if(this.money>Number.MAX_SAFE_INTEGER-300) throw new Error("money overflow");
      this.money+=300; this.grid[nr][nc]=0; event="pickup_money_300";
    } else if(tile===0) {
      if([0,99].includes(this.grid[this.row][this.col])) this.grid[this.row][this.col]=0;
      this.row=nr; this.col=nc; event="move";
    } else if(tile===1) event="wall";
    else throw new Error("unsupported tile "+tile+"; refusing to infer its Flash side effects");
    return {event,row:this.row,col:this.col,money:this.money};
  }
}
