export const state={
 user:null,chosenRole:"js",roles:[],domains:[],resumes:[],preferences:[],jobs:[],candidates:[],report:null,
 documents:[],nativeTemplate:null,imported:null,builder:null,builderSection:"personal",builderDirty:false,
 careerDomains:new Set(),careerText:"",careerDoc:null,careerResult:null,
 atsText:"",atsResult:null,jdText:"",jdDesc:"",jdResult:null,
 selectedOverview:new Set(),selectedRoles:new Set(),selectedCandidates:new Set(),roleOverrides:{},industry:"Software / IT",reviewIndustry:"Software / IT",overviewIndustry:"Software / IT",screenResult:null,reviewId:null,reviewKeys:new Set(),
 openingDraft:null,uploadErrors:[],busy:false
};
export function resetWorkspace(){
 Object.assign(state,{roles:[],domains:[],resumes:[],preferences:[],jobs:[],candidates:[],report:null,documents:[],nativeTemplate:null,imported:null,builder:null,builderSection:"personal",builderDirty:false,careerDomains:new Set(),careerText:"",careerDoc:null,careerResult:null,atsText:"",atsResult:null,jdText:"",jdDesc:"",jdResult:null,selectedOverview:new Set(),selectedRoles:new Set(),selectedCandidates:new Set(),roleOverrides:{},industry:"Software / IT",reviewIndustry:"Software / IT",overviewIndustry:"Software / IT",screenResult:null,reviewId:null,reviewKeys:new Set(),openingDraft:null,uploadErrors:[]});
}
export const byKey=key=>state.roles.find(r=>r.key===key);
