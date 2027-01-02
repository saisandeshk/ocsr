// Words that people give to things of their own. Every one of them is also the name of something in some library: `count` of itertools,
// `data` of torch, `index` of the C library. Who types one of them means his own, unless he says otherwise.
// Counted in some thousand programs of courses, and put together by hand.

import type { Whose } from "./lsp.ts";

export const ordinary = new Set(
  `abort aborted abs acc access accuracy action active actual add after age alive all allowed alpha amount anchor angle animation annotate answer answers any
append apply arc area arg args argv arr array article ask asset assume atom attempt attr attrs audio author auto avail average avg axis back backup bad balance
band bank bar base baseline batch batches before begin best beta bias big bin binary bins bit bits black blend blob block blocks blue board body book bool
booleans bootstrap bottom bound bounds box boxes branch broken bucket buckets budget buf buffer bug build builder builds bytes cache call callback calls camera
capacity card cards case cases cast cat cell cells center chain chance change channel channels char characters chars chart check checkpoint checkpoints checks
child children choice choices chosen chunk chunks circle city class clean clear client clip clock clone close cluster cmd code codes coin coins col color colors
cols column columns command comment common compare compile component compose composite concat cond condition conf config conn connect connection const constants
contains content context control conv convert cook coord coords copy core corpus correct cost costs count counter counts cov cpu create cube cur current cursor
curve custom cut cycle cycles damping data database dataset date day days db dead debug decay decimal decode decrease deep default degree delay delete delimiter
delta dense density depth derivative desc description dest destroy det detail details device diag dict dictionaries diff difference digit digits dim dims dir
direction directory disconnect discount disk display dist distance div divide doc docs domain done dot down draw drop dropout dst dump duration each edge edges
elem element elements email embed embedding embeddings empty enable encode end ends energy engine entries entry env epoch epochs eps epsilon equal err error
errors estimate eval even event events every exact example examples exceptions executable exist exists exit exp expand expect expected extra eye face fact
factor factors fail failed false families family fast feature features fee fibonacci field fields fig figure file filename files fill filter final find finished
first fit fix fixed fixture flag flags flash flat flatten flip float floats flow flush folder folds follow font food force form format forward found fraction
frame frames freq frequency fresh front fruit full fun func function functional fuse gain gamma gap gate gather generate generator get given goal gold good grad
gradient graph graphics green greet grid ground group groups grow growth guess guest half handle handler hash head header heads heap height held help hidden
high hist histogram history hit hits home host hostname hot hour hours house id ids idx image images increase indent index indices info init inner input inputs
insert inside install instance int integers interpolate inv item items iter iteration job jobs join just key keys kind kinds label labels lam lambda lane large
last latency later layer layers layout lead leaf left leg legend len length lengths less letter letters level levels lib library light like limit limits line
linear lines link links list lists load local lock locks log logger logit logits logs long look lookup loop loss losses lost low lower machine magnitude main
make many map mark marker mask mass master match matches matrix max maximum mean means measure median mem member memo memory merge mesh message messages meta
method metric metrics mid middle min minimize minimum minus minutes misses missing mix mode model models module modules momentum money month more most move
moves msg mul multiply music my name names near need neg negative neighbor neighbors net network never new next nil node nodes noise none norm normal normalize
note notes now null num number numbers obj object objects odd off offset ok old once one ones only op open ops optimize optimizer optimizers option options
order orders origin original other out outer output outputs over owner pack package pad page pages pair pairs panel paper param parameter parameters params
parent parents parse parser part parts pass past patch patches path paths patient pattern peak people percent percentile perm permutation person phase phone
photo pick picked picture pid pie piece pieces pipeline pivot pixel pixels place places plain plan plane platform plot point pointer points policies policy pool
pop port pos position positions positive post power pred predict prediction predictions prefix prev previous price prices prime primes print prob probability
problem probs process prod product profile program progress project promises prompt property proportion prune push put quantity queries query question questions
queue quick quit radius raises random range rank ranks rate rates ratio raw reach read reader ready real reason rec receive recent record records rect red
redirect reduce ref region register reject rel relative release remove rename rep repeat repeats replace reply report request requests res reset reshape
residual resize resolve resp response rest result results ret retry return returns reverse review reward right ring road robot role room root rotate round route
row rows rule rules run runs safe sample samples save say scale scatter schedule scheduler schema scope score scores screen search second seconds secret section
see seed seen segment select self send sent sentence sep sequence series server service session set sets setting settings setup shape shapes share shift ship
shop short should show shown shuffle side sig sigma sign signal signals similar simple simplify single size sizes skip slice slices slot slots slow small smooth
snapshot sock solution solutions solve some sort source sources space span sparse spatial spec special speed split splits square src stack stage start starts
stat state states static statistics stats status std stderr stdin stdout step steps stock stop store story str strategies stream street strict stride string
strings struct student students style sub subscribe subset subtract succ success suffix suite sum summary summation sums support suppress swap switch symbol
symbols sync system table tables tag tags tail take target targets task tasks team temp temperature template term terms test tests text texts theta thing things
threshold throw ticker tile time timeout times title tmp today todo token tokens tolerance tool tools top topic total totals trace tracing track train training
transform transpose tree trend trial trials triangle true truth try tuples turn type types under uniform unique unit units unknown unpack unsafe unsubscribe
until untouched update upper url usage use used user users utils val valid validate validation vals value values var variable variance variant vec vector
vectors velocity verify version vertex vertices vet view visible visit visited visits voltage volume vote wait walk wall want warm warmup watch wave way ways
weight weights what when where which while white whole width win wind window windows wins word words work worker workers world worst wrap write writer wrong xs
year years yes ys zero zeros zip zone`.split(/\s+/),
);
/** Whose a name is that would bring an import, by the name alone. `sure`: what in this language stands for one thing. */
export const foreign = (name: string, sure?: { has(name: string): boolean }): Whose =>
  sure?.has(name) ? "known" : ordinary.has(name) ? "any" : "maybe";
const all = [...ordinary].sort();
/** Whether one of them begins with these letters: somebody may still be writing it. */
export function begun(letters: string) {
  let [a, b] = [0, all.length];
  while (a < b) {
    const i = (a + b) >> 1;
    if (all[i] < letters) a = i + 1;
    else b = i;
  }
  return !!all[a]?.startsWith(letters);
}
