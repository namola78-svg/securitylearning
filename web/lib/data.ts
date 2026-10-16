export type Course = {
  id: string;
  name: string;
  shortName: string;
  category: string;
  description: string;
  progress: number;
  lessons: number;
  studied: number;
  color: string;
};

export type Concept = {
  id: string;
  title: string;
  courseId: string;
  unit: string;
  summary: string;
  definition: string;
  example: string;
  related: string[];
  prerequisites: string[];
};

export const courses: Course[] = [
  { id: "isms-p", name: "ISMS-P 인증심사원", shortName: "ISMS-P", category: "개인정보·보안 관리", description: "정보보호 및 개인정보보호 관리체계의 구조와 점검 흐름을 학습합니다.", progress: 68, lessons: 42, studied: 28, color: "blue" },
  { id: "cppg", name: "CPPG 개인정보관리사", shortName: "CPPG", category: "개인정보", description: "개인정보 처리 원칙과 안전한 관리 실무의 기초를 다집니다.", progress: 42, lessons: 36, studied: 15, color: "indigo" },
  { id: "security-engineer", name: "정보보안기사", shortName: "정보보안기사", category: "정보보안", description: "보안 관리, 시스템, 네트워크의 핵심 개념을 폭넓게 복습합니다.", progress: 31, lessons: 54, studied: 17, color: "cyan" },
  { id: "security-industrial", name: "정보보안산업기사", shortName: "정보보안산업기사", category: "정보보안", description: "정보보안 실무에 필요한 주요 개념과 용어를 단계별로 익힙니다.", progress: 18, lessons: 40, studied: 7, color: "slate" },
  { id: "sw-weakness", name: "SW보안약점진단원", shortName: "SW보안약점진단원", category: "소프트웨어 보안", description: "소프트웨어 보안 약점 진단의 관점과 안전한 코드 원리를 살펴봅니다.", progress: 54, lessons: 28, studied: 15, color: "indigo" },
  { id: "information-engineer", name: "정보처리기사", shortName: "정보처리기사", category: "정보기술", description: "데이터, 소프트웨어, 시스템의 기초 개념을 연결해 학습합니다.", progress: 76, lessons: 48, studied: 36, color: "blue" },
  { id: "information-industrial", name: "정보처리산업기사", shortName: "정보처리산업기사", category: "정보기술", description: "정보 처리의 주요 용어와 원리를 명확하게 정리합니다.", progress: 24, lessons: 34, studied: 8, color: "slate" },
];

export const concepts: Concept[] = [
  { id: "least-privilege", title: "최소 권한 원칙", courseId: "isms-p", unit: "접근 통제", summary: "업무 수행에 필요한 권한만 부여하고 불필요한 권한은 제한하는 원칙입니다.", definition: "최소 권한 원칙은 사용자·프로세스·시스템에 업무 목적을 달성하는 데 필요한 최소 수준의 접근 권한만 부여하도록 하는 보안 설계 원칙입니다. 권한은 역할과 책임에 따라 구분하고, 정기적으로 적정성을 검토합니다.", example: "읽기만 필요한 담당자에게 데이터 수정 권한을 주지 않고, 관리자 권한은 승인된 운영 작업에만 부여합니다.", related: ["role-access", "access-review", "separation-duties"], prerequisites: ["identity-authentication"] },
  { id: "role-access", title: "역할 기반 접근 통제", courseId: "security-engineer", unit: "접근 통제", summary: "개별 사용자 대신 역할에 권한을 연결해 일관되게 관리합니다.", definition: "역할 기반 접근 통제는 조직의 직무 역할에 권한을 연결하고 사용자를 역할에 배정해 접근을 관리하는 모델입니다. 역할 정의와 배정은 업무 분장 및 승인 절차와 함께 설계합니다.", example: "회계 조회 역할에는 조회 권한을 연결하고, 해당 업무 담당자를 그 역할에 배정합니다.", related: ["least-privilege", "separation-duties", "access-review"], prerequisites: ["identity-authentication"] },
  { id: "access-review", title: "접근 권한 검토", courseId: "isms-p", unit: "접근 통제", summary: "권한의 필요성과 적정성을 주기적으로 확인하는 관리 활동입니다.", definition: "접근 권한 검토는 계정의 소유자, 권한 범위, 업무상 필요성을 정해진 주기에 확인하고 변경·회수 결과를 기록하는 활동입니다.", example: "부서 이동자와 퇴직자의 권한을 확인하고, 불필요한 계정이나 권한은 회수합니다.", related: ["least-privilege", "role-access"], prerequisites: ["identity-authentication"] },
  { id: "separation-duties", title: "직무 분리", courseId: "cppg", unit: "관리적 보호조치", summary: "중요한 업무 권한과 책임을 한 사람에게 집중시키지 않도록 분리합니다.", definition: "직무 분리는 오류나 부정행위를 예방하고 탐지할 수 있도록 중요 업무의 실행, 승인, 검토 책임을 적절히 나누는 통제 원칙입니다.", example: "권한 신청자와 승인자를 분리하고, 운영 변경의 실행자와 검토자를 다르게 지정합니다.", related: ["least-privilege", "role-access"], prerequisites: [] },
  { id: "identity-authentication", title: "식별과 인증", courseId: "security-engineer", unit: "보안 기초", summary: "식별은 주체를 구분하고 인증은 그 주체가 주장한 신원인지 확인합니다.", definition: "식별은 시스템에 접근하려는 주체의 식별자를 제시하는 과정이고, 인증은 비밀번호·소유 토큰·생체 정보 등 검증 수단을 사용해 그 주체의 신원을 확인하는 과정입니다.", example: "사용자 ID를 입력하는 것은 식별이고, 비밀번호와 추가 인증 수단을 확인하는 것은 인증에 해당합니다.", related: ["least-privilege", "role-access", "access-review"], prerequisites: [] },
  { id: "input-validation", title: "입력값 검증", courseId: "sw-weakness", unit: "안전한 입력 처리", summary: "외부에서 전달된 입력이 기대한 형식과 범위에 맞는지 확인합니다.", definition: "입력값 검증은 신뢰할 수 없는 입력을 사용하기 전에 허용된 형식, 길이, 범위, 문맥에 부합하는지 확인하는 방어 방법입니다. 출력 인코딩 등 다른 통제와 함께 사용합니다.", example: "숫자 필드에 허용된 정수 범위만 받도록 하고, 데이터베이스 질의에는 매개변수화된 방식을 사용합니다.", related: ["least-privilege", "secure-design"], prerequisites: [] },
  { id: "control-purpose", title: "보안 통제의 목적", courseId: "security-industrial", unit: "보안 관리 기초", summary: "통제가 줄이려는 위험과 확인할 결과를 함께 정리합니다.", definition: "보안 통제는 식별한 위험을 예방·탐지·완화하기 위해 선택하는 관리적·기술적·물리적 조치입니다. 통제를 정할 때는 목적, 책임자, 적용 범위와 확인 방법을 함께 기록하는 연습이 필요합니다.", example: "권한 검토 활동은 불필요한 접근을 찾아 회수하는 것을 목적으로 하고, 검토 기록과 회수 결과를 확인 자료로 남길 수 있습니다.", related: ["access-review", "least-privilege"], prerequisites: [] },
  { id: "secure-design", title: "보안 설계 원칙", courseId: "information-engineer", unit: "소프트웨어 설계", summary: "초기 설계 단계에서 위협과 통제를 고려해 시스템을 구성합니다.", definition: "보안 설계는 시스템의 목적, 경계, 자산, 위협과 요구사항을 고려해 예방·탐지·대응 통제를 구조에 반영하는 활동입니다.", example: "데이터 흐름을 정리해 신뢰 경계를 식별하고 각 경계의 검증과 권한 확인을 설계합니다.", related: ["input-validation", "least-privilege"], prerequisites: [] },
  { id: "relational-data-model", title: "관계형 데이터 모델", courseId: "information-industrial", unit: "데이터베이스 기초", summary: "테이블과 키를 사용해 데이터 항목 사이의 구조를 표현합니다.", definition: "관계형 데이터 모델은 데이터를 행과 열로 구성된 관계(테이블)에 표현하고, 키를 사용해 행을 식별하거나 테이블 사이의 연결을 나타냅니다. 데이터 구조를 이해하는 기초 학습 예시입니다.", example: "학생 테이블의 학번을 기본 키로 두고, 수강 테이블에서 학번을 참조해 학생과 과목의 관계를 표현할 수 있습니다.", related: ["secure-design"], prerequisites: [] },
];

export const flashcards = [
  { id: "fc-1", conceptId: "least-privilege", front: "최소 권한 원칙이란 무엇인가요?", back: "업무 수행에 필요한 최소한의 권한만 부여하고 불필요한 접근을 제한하는 원칙입니다." },
  { id: "fc-2", conceptId: "identity-authentication", front: "식별과 인증의 차이는 무엇인가요?", back: "식별은 주체가 누구인지 표시하는 단계이고, 인증은 주장한 신원이 맞는지 검증하는 단계입니다." },
  { id: "fc-3", conceptId: "input-validation", front: "입력값 검증에서 확인할 요소를 두 가지 말해보세요.", back: "입력 형식과 허용 범위입니다. 상황에 따라 길이, 문맥, 인코딩도 확인합니다." },
  { id: "fc-4", conceptId: "control-purpose", front: "보안 통제를 정할 때 함께 기록할 항목은 무엇인가요?", back: "통제의 목적, 책임자, 적용 범위, 그리고 효과를 확인할 방법을 정리합니다." },
  { id: "fc-5", conceptId: "relational-data-model", front: "관계형 데이터 모델에서 테이블 사이의 연결에 활용하는 것은 무엇인가요?", back: "키를 사용합니다. 기본 키는 행을 식별하고 외래 키는 다른 테이블의 키를 참조할 수 있습니다." },
];

export const quizQuestions = [
  { id: "q-1", conceptId: "least-privilege", prompt: "최소 권한 원칙을 가장 잘 설명한 것은 무엇인가요?", options: ["모든 사용자에게 동일한 관리자 권한을 부여한다", "업무 수행에 필요한 최소 수준의 권한만 부여한다", "권한을 한 번 부여하면 회수하지 않는다", "사용자별로 권한 검토를 생략한다"], answer: 1, explanation: "최소 권한 원칙은 업무에 필요한 범위만 권한을 부여하고 불필요한 권한을 제한합니다." },
  { id: "q-2", conceptId: "identity-authentication", prompt: "사용자 ID를 입력하는 단계에 해당하는 것은 무엇인가요?", options: ["인가", "식별", "감사", "암호화"], answer: 1, explanation: "식별은 주체의 식별자를 제시하는 단계입니다. 인증은 그 신원을 확인합니다." },
  { id: "q-3", conceptId: "input-validation", prompt: "신뢰할 수 없는 입력을 처리할 때 적절한 기본 조치는 무엇인가요?", options: ["형식과 허용 범위를 확인한다", "검증 없이 문자열을 질의문에 연결한다", "오류 메시지를 모두 숨기고 검증도 생략한다", "입력은 내부 사용자에게서만 온다고 가정한다"], answer: 0, explanation: "입력값은 형식과 범위를 확인하고 안전한 질의 작성 방식 등 문맥에 맞는 통제를 함께 적용합니다." },
  { id: "q-4", conceptId: "control-purpose", prompt: "보안 통제의 효과를 확인하기 위해 구체적으로 정리할 항목은 무엇인가요?", options: ["통제 목적과 확인 방법", "개인별 학습 시간만", "관련 위험을 기록하지 않는 것", "책임자를 지정하지 않는 것"], answer: 0, explanation: "이 합성 예시에서는 통제 목적과 함께 책임, 범위, 확인 방법을 정리합니다." },
  { id: "q-5", conceptId: "relational-data-model", prompt: "관계형 데이터 모델에서 각 행을 고유하게 식별하는 데 주로 사용하는 것은 무엇인가요?", options: ["기본 키", "화면 색상", "파일 확장자", "세션 타이머"], answer: 0, explanation: "기본 키는 테이블의 각 행을 식별하는 데 사용합니다." },
];

export const exams = [
  { id: "demo-foundations", title: "보안 기초 점검", questions: 5, duration: 10, label: "개념 확인" },
  { id: "demo-access", title: "접근 통제 미니 모의고사", questions: 8, duration: 15, label: "주제별 연습" },
];

export interface LearningDataSource {
  listCourses(): readonly Course[];
  getCourse(id: string): Course | undefined;
  listConcepts(): readonly Concept[];
  getConcept(id: string): Concept | undefined;
  conceptsForCourse(courseId: string): readonly Concept[];
  listFlashcards(): readonly (typeof flashcards)[number][];
  listQuizQuestions(): readonly (typeof quizQuestions)[number][];
  listExams(): readonly (typeof exams)[number][];
}

export const syntheticLearningDataSource: LearningDataSource = {
  listCourses: () => courses,
  getCourse: (id) => courses.find((course) => course.id === id),
  listConcepts: () => concepts,
  getConcept: (id) => concepts.find((concept) => concept.id === id),
  conceptsForCourse: (courseId) => concepts.filter((concept) => concept.courseId === courseId),
  listFlashcards: () => flashcards,
  listQuizQuestions: () => quizQuestions,
  listExams: () => exams,
};

export const listCourses = () => syntheticLearningDataSource.listCourses();
export const getCourse = (id: string) => syntheticLearningDataSource.getCourse(id);
export const listConcepts = () => syntheticLearningDataSource.listConcepts();
export const getConcept = (id: string) => syntheticLearningDataSource.getConcept(id);
export const conceptsForCourse = (courseId: string) => syntheticLearningDataSource.conceptsForCourse(courseId);
export const listFlashcards = () => syntheticLearningDataSource.listFlashcards();
export const listQuizQuestions = () => syntheticLearningDataSource.listQuizQuestions();
export const listExams = () => syntheticLearningDataSource.listExams();
