/* Bounded, single-request prefetch. Stored timestamps remain the playback clock. */
class FrameBuffer {
  constructor(loader, onReady, onError, limit=36) {
    this.loader=loader; this.onReady=onReady; this.onError=onError; this.limit=limit;
    this.generation=0; this.cache=new Map(); this.pending=null; this.total=0;
  }
  reset(total) {
    this.generation++; this.pending?.abort(); this.pending=null;
    this.cache.clear(); this.total=total;
  }
  get(index) { return this.cache.get(index); }
  ensure(index) {
    if(this.pending || index<0 || index>=this.total)return;
    let start=index;
    while(start<Math.min(this.total,index+12) && this.cache.has(start))start++;
    if(start>=Math.min(this.total,index+12))return;
    const generation=this.generation, controller=new AbortController();
    this.pending=controller;
    Promise.resolve().then(()=>this.loader(start,Math.min(12,this.total-start),controller.signal))
      .then(frames=>{
        if(this.generation!==generation)return;
        for(const frame of frames){
          this.cache.set(frame.index,frame.image);
          while(this.cache.size>this.limit)this.cache.delete(this.cache.keys().next().value);
        }
        this.pending=null;
        this.onReady();
      }).catch(error=>{
        if(this.generation===generation && error.name!=='AbortError')this.onError(error);
      }).finally(()=>{if(this.pending===controller)this.pending=null;});
  }
}
if(typeof module!=='undefined')module.exports={FrameBuffer};
