# Meeting Service AWS 배포 작업 기록

## 2026-11-27 (Asia/Seoul) — 강의 12 재개

### 범위와 실행 환경

- 원본: Downloads의 `a5664737-fe39-4484-959b-03327843c4d1_ExportBlock-78f1f438-a8dc-4fb0-b329-08a430532da0.zip`, HTML 제목 `이미지 레지스트리와 버전 관리`, 순서 12.
- HTML 전체 내용을 읽어 순서를 확인했다. 저장소 준비 → linux/amd64 빌드 → ECR 로그인·태그·게시 → 다이제스트/매니페스트 확인 → 읽기 정책 → EC2 역할 → 인스턴스 연결까지다. EC2 Docker Pull·컨테이너 실행은 이 강의에 포함되지 않는다.
- 실제 프로젝트: `C:\encore\2)meeting-service-deployment`. 처음 열린 `aio-03-p2-team3`는 별도 프로젝트이며 수정하지 않았다.
- 로컬 PowerShell, AWS CLI `C:\Program Files\Amazon\AWSCLIV2\aws.exe`, 프로필 `course-deploy`, 리전 `ap-northeast-2`.
- Docker CLI: `C:\Users\Playdata\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe`. 절대 경로로 실행 성공. 설치/PATH 변경 없음.
- SSH: `C:\Windows\System32\OpenSSH\ssh.exe`, 기존 PEM으로 BatchMode/StrictHostKeyChecking 접속 성공. 키 내용과 자격증명은 출력하지 않았다.
- 시작 시 Git: `main...origin/main`, 기존 `backend/serve.py` 수정 및 `.vscode/` 미추적. 기존 변경은 보존했다. 기존 Markdown 작업 로그는 찾지 못해 이 파일을 새로 작성했다.

### 실행 명령과 결과

아래 AWS 조회는 모두 `--profile course-deploy --no-cli-pager`, ECR/EC2 조회는 `--region ap-northeast-2`로 수행했다. Docker는 위 절대 경로를 사용했다.

| 번호 | 실행/관찰 | 결과 |
|---|---|---|
| 1 | `git status --short --branch`, 파일 목록·Dockerfile·.dockerignore 읽기 | 기존 사용자 변경 확인. Dockerfile은 인수인계 내용과 일치. 환경 파일·PEM·키·가상환경 등 제외 규칙 확인. 빌드하지 않음 |
| 2 | `aws sts get-caller-identity` | 계정 `324037277589`, `arn:aws:iam::324037277589:user/student` |
| 3 | `aws ecr describe-repositories --repository-names meeting-api meeting-web` | 두 저장소 모두 IMMUTABLE/AES256 |
| 4 | 각 저장소 `aws ecr batch-get-image --repository-name <이름> --image-ids imageTag=release-01` | 실패 항목 없음. 기존 게시 다이제스트와 일치. OCI Image Index 확인 |
| 5 | 각 ECR 전체 주소에 `docker buildx imagetools inspect <주소>:release-01` | 두 이미지 모두 linux/amd64 실행 매니페스트 + unknown/unknown attestation. 기존 로그인으로 조회 성공, 재로그인 불필요 |
| 6 | 각 실행 매니페스트 digest에 `aws ecr batch-get-image` | OCI 실행 매니페스트와 config digest 확인 |
| 7 | `docker image inspect`로 네 로컬 태그의 Id/Created/Os/Architecture/RepoTags/RepoDigests/Descriptor 조회, Config/RootFS는 메모리 내 비교 후 일치 여부만 출력 | latest와 release-01 모두 linux/amd64. 서비스별 RootFS와 Config 일치 |
| 8 | `docker image ls --tree meeting-api`, `docker image ls --tree meeting-web` | 서비스별 latest/release-01의 실행 매니페스트 동일. 아래 표 참고 |
| 9 | `docker ps -a` | 로컬에 다른 프로젝트 컨테이너가 실행 중. Meeting 이미지 참조 컨테이너는 출력에 없음. 변경 없음 |
| 10 | `aws iam get-policy --policy-arn arn:aws:iam::324037277589:policy/MeetingEcrPull`, `aws iam list-policies --scope Local`에서 이름 검색 | GetPolicy는 NoSuchEntity. 이름 검색도 빈 결과로 다른 경로의 동명 정책이 없음을 확인 |
| 11 | `aws iam get-role --role-name meeting-ec2-pull`, `aws iam get-instance-profile --instance-profile-name meeting-ec2-pull` | 모두 NoSuchEntity |
| 12 | `aws ec2 describe-instances --filters Name=private-ip-address,Values=172.31.11.172`, `describe-iam-instance-profile-associations` 대상 ID 필터 | 아래 EC2 확인. 프로필 연결 없음 |
| 13 | `aws iam simulate-principal-policy`로 CreatePolicy/CreateRole/AttachRolePolicy/CreateInstanceProfile/AddRoleToInstanceProfile/PassRole/AssociateIamInstanceProfile 조회 | 7개 작업 모두 allowed. 시뮬레이션 결과이며 실제 변경 성공을 보장하는 검증은 아님 |
| 14 | SSH에서 `hostname`, `uname -m`, `aws sts get-caller-identity --no-cli-pager`, Docker 컨테이너/이미지 목록, credentials 파일 존재 여부 확인 | 호스트명 일치, x86_64. STS는 NoCredentials. 컨테이너·이미지 목록 비어 있음. `~/.aws/credentials` 파일 없음(다른 모든 자격증명 경로 부재까지 증명하지는 않음) |

### 이미지 식별자와 불일치 판정

| 항목 | meeting-api | meeting-web |
|---|---|---|
| ECR release-01 / 로컬 latest 인덱스 | `sha256:50e5947332cea302bee5d567e14b450821c7e19db7743092562386d2a243f38f` | `sha256:179a5d4f1f4072dd276abdbd502db35b633d8cbb4769facd08ebaca9da39c5e2` |
| 로컬 release-01 인덱스 | `sha256:33fa259585863674e16243300ee76af9e098eded40fe5fdce9f23639634f9454` | `sha256:80e292133581808a4f5e2c3cfc3a01a526bd3c00a6dd69d2f7e6943cc3130e86` |
| 공통 linux/amd64 실행 매니페스트 | `sha256:63126c4f9fc47413f1850582939786a78bcbecb0ec09e95d81c88958d95d466c` | `sha256:74e549ef0bb23f90f7a31f9a85276e1b73d7d1fe7bec34e3cc4c8781e54c61dc` |
| ECR 실행 이미지 config | `sha256:14f2f6033408941ee8e473a14e30d2f3e37cafcfe8dc3ef90d26ed5112807f4c` | `sha256:644a78231d92e348f96a638d361eb55e96363c2fb8a539c07f4f0ffc2ef602f1` |
| 로컬 두 태그의 Created (UTC) | `2026-11-26T00:50:02.628622226Z` | `2026-11-26T01:17:32.279752072Z` |

ECR의 unknown/unknown 항목에는 `vnd.docker.reference.type=attestation-manifest`가 있으며 reference.digest는 대응하는 실행 매니페스트를 가리킨다.

현재 Docker 환경에서 표시한 로컬 Id는 Descriptor의 OCI 인덱스 digest와 같았다. 실행 이미지 config digest와는 다르다. 로컬 latest의 ECR 주소 RepoDigests도 게시 인덱스 digest와 일치한다. 로컬 release-01도 같은 실행 매니페스트를 가리키므로 실행 이미지 불일치로 판단하지 않는다. 상위 인덱스 내용은 서로 다르지만 로컬 두 인덱스의 attestation 차이 등 세부 원인까지는 확정하지 않았다.

강의는 로컬 release-01에서 ECR 태그를 붙이지만 이전 작업은 latest에서 붙였다. 경로 차이는 있으나 확인된 실행 이미지는 동일하다. 재빌드·재게시·로컬 태그 덮어쓰기는 필요하지 않으며 수행하지 않았다. 이 판정은 현재 작업 트리와 이미지 소스가 동일하다는 증명은 아니다. 작업 트리에 기존 미커밋 수정이 있다.

### EC2와 승인 전 오류 (이력)

- 인스턴스: `i-05c2c90066ab3ce03`, running, Public IP `3.36.86.199`, Private IP `172.31.11.172`, 호스트 `ip-172-31-11-172`, x86_64.
- IAM 인스턴스 프로필/association 없음.
- IMDS endpoint enabled, HttpTokens required(IMDSv2), hop limit 2. 설정 변경 없음.
- STS 오류: `NoCredentials: Unable to locate credentials`.
- 역할 연결이 없는 상태이며 EC2가 사용할 자격증명을 찾지 못했다. 장기 키 복사나 임시 토큰 전달로 우회하지 않았다.

### 승인 전 구체적 변경안 (이력)

사용자 요청이 IAM 변경 전 승인을 요구하므로 아래 작업은 아직 수행하지 않았다. 강의 HTML의 정책은 인수인계 정책과 일치한다.

1. `MeetingEcrPull` 고객 관리 정책 생성. 다음 권한만 포함:
   - `ecr:GetAuthorizationToken`: Resource `*`.
   - `ecr:BatchCheckLayerAvailability`, `ecr:GetDownloadUrlForLayer`, `ecr:BatchGetImage`: `arn:aws:ecr:ap-northeast-2:324037277589:repository/meeting-api` 및 `arn:aws:ecr:ap-northeast-2:324037277589:repository/meeting-web`만.
2. `meeting-ec2-pull` 역할 생성. 신뢰 정책은 Version `2012-10-17`, Effect `Allow`, Principal Service `ec2.amazonaws.com`, Action `sts:AssumeRole`. 위 정책만 연결.
3. 동명 인스턴스 프로필 생성 및 위 역할 추가(CLI에서는 별도 절차).
4. `ap-northeast-2`의 `i-05c2c90066ab3ce03`에 위 프로필 연결. 기존 역할 교체 없음.
5. 사용자 승인 후 연결이 끝나면 EC2 STS로 계정 및 `assumed-role/meeting-ec2-pull/i-05c2c90066ab3ce03` 확인. Pull·컨테이너 실행은 수행하지 않음.

위 조사 시점에는 미승인 상태였으며 AWS 리소스 변경이 없었다. 이후 승인 및 실행 결과는 아래에 기록한다. 커밋·push·PR·병합, 코드 테스트·린트·빌드는 수행하지 않았다.

### 고정된 10개 항목 기준 진행률

| 번호 | 작업 | 상태 |
|---|---|---|
| 1 | ECR 저장소 설정 검증 | 완료, 재조회 |
| 2 | Docker 이미지 플랫폼 검증 | 완료, 재조회 |
| 3 | 로컬 이미지 ID 비교 | 완료, 재조회 |
| 4 | ECR 다이제스트 검증 | 완료, 재조회 |
| 5 | ECR 매니페스트 플랫폼 검증 | 완료 |
| 6 | 로컬 release-01 태그 불일치 정리 | 완료: 같은 실행 매니페스트, 수정 불필요로 판정 |
| 7 | MeetingEcrPull IAM 정책 생성 | 완료, 사용자 승인 후 생성 및 정책 내용 조회 |
| 8 | meeting-ec2-pull IAM 역할 생성 | 완료, 정책 연결 및 동명 인스턴스 프로필 생성·역할 추가 |
| 9 | EC2 IAM 역할 연결 | 완료, association 상태 associated |
| 10 | EC2 STS 인증 재검증 | 완료, 예상 계정과 assumed-role ARN 확인 |

현재 진행률: 10/10 = 100%. 전체 서비스 배포 진행률이 아니라 인수인계의 고정 작업 목록 기준이다. 승인 전 조사 시점은 6/10이었다. 현재 BLOCKED 항목 없음. 강의 12의 범위와 추가 요청한 STS 확인까지 완료했다. 이후 작업은 다음 강의 범위와 사용자 요청을 확인한 뒤 진행한다.

### 2026-11-27 14:00~14:02 KST — 승인 후 IAM 변경 및 STS 확인

사용자가 `MeetingEcrPull 정책과 meeting-ec2-pull 역할·프로필을 생성하고 해당 EC2에 연결한 뒤, STS 인증 확인과 작업 로그 업데이트까지` 명시적으로 승인했다.

실행 환경은 동일한 로컬 PowerShell/AWS course-deploy 프로필과 EC2 SSH다. 변경 직전 STS로 계정 `324037277589`를 재확인했고, 대상 EC2가 running이며 기존 프로필이 없음을 확인했다. 정책·역할·프로필도 다시 조회해 NoSuchEntity를 확인한 뒤 생성했다. AWS CLI 각 단계 실패 시 후속 변경이 중단되도록 실행했다.

| 순서 | 실행 명령 (공통 옵션 생략) | 결과 |
|---|---|---|
| 1 | `aws iam create-policy --policy-name MeetingEcrPull --policy-document file://<임시 정책 JSON>` | 성공, 기본 버전 v1. 생성 시각 2026-11-27 14:00:26 KST |
| 2 | `aws iam create-role --role-name meeting-ec2-pull --assume-role-policy-document file://<임시 신뢰 JSON>` | 성공. EC2 서비스만 sts:AssumeRole 신뢰 |
| 3 | `aws iam attach-role-policy --role-name meeting-ec2-pull --policy-arn arn:aws:iam::324037277589:policy/MeetingEcrPull` | 성공 |
| 4 | `aws iam create-instance-profile --instance-profile-name meeting-ec2-pull` | 성공 |
| 5 | `aws iam add-role-to-instance-profile --instance-profile-name meeting-ec2-pull --role-name meeting-ec2-pull` | 성공 |
| 6 | `aws ec2 associate-iam-instance-profile --instance-id i-05c2c90066ab3ce03 --iam-instance-profile Name=meeting-ec2-pull` | 최초 시도는 InvalidParameterValue: Invalid IAM Instance Profile name. 후속 변경 중단 |
| 7 | `aws iam get-instance-profile`, `aws iam get-policy-version --version-id v1`, `aws iam list-attached-role-policies` | 프로필에 예상 역할이 포함됨, 정책 내용이 승인된 읽기 권한과 일치, 연결 정책은 MeetingEcrPull 하나임을 확인 |
| 8 | 같은 EC2에 `aws ec2 associate-iam-instance-profile --iam-instance-profile Arn=arn:aws:iam::324037277589:instance-profile/meeting-ec2-pull` | 성공, association `iip-assoc-0b82300c8dc14de5b` |
| 9 | 기존 PEM/StrictHostKeyChecking/BatchMode로 SSH 후 `aws sts get-caller-identity --no-cli-pager` | 성공, 아래 예상 계정과 ARN 반환 |
| 10 | `aws ec2 describe-iam-instance-profile-associations --association-ids iip-assoc-0b82300c8dc14de5b` | 상태 `associated`, 대상 인스턴스와 프로필 ARN 일치 |

첫 연결 오류는 생성 직후 IAM 정보 전파 지연 가능성이 있다. 원인을 확정하지는 않았으며 프로필 존재·역할 포함 여부를 확인한 뒤 ARN으로 재시도해 해결했다. 프로필 재생성, 권한 확대, 기존 역할 교체는 하지 않았다.

실제 STS 결과:

```json
{
  "UserId": "AROAUW4RAO6KTNBBEMKZS:i-05c2c90066ab3ce03",
  "Account": "324037277589",
  "Arn": "arn:aws:sts::324037277589:assumed-role/meeting-ec2-pull/i-05c2c90066ab3ce03"
}
```

변경 AWS 리소스:

- 정책 `arn:aws:iam::324037277589:policy/MeetingEcrPull`: 두 저장소 읽기 및 레지스트리 인증 토큰 발급만 허용.
- 역할 `arn:aws:iam::324037277589:role/meeting-ec2-pull`: EC2 신뢰, 위 정책 연결.
- 프로필 `arn:aws:iam::324037277589:instance-profile/meeting-ec2-pull`: 위 역할 포함.
- 대상 EC2 `i-05c2c90066ab3ce03`: 위 프로필 연결.

변경 로컬 파일은 이 작업 로그뿐이다. 정책·신뢰 JSON은 비밀값 없이 로컬 임시 디렉터리에 작성해 CLI 입력으로 사용했다. Access Key/Secret/Session Token을 출력·복사·기록하지 않았다. EC2 장기 자격증명 추가 없음. ECR 이미지·태그·설정, 보안 그룹, 애플리케이션 코드·컨테이너는 변경하지 않았다. Docker Pull, 컨테이너 실행, 코드 테스트·빌드·린트, 커밋·push·PR·병합은 수행하지 않았다. 승인 범위의 IAM 설정 조회와 STS 확인을 완료했다.

## 2026-11-27 — 강의 13: EC2 컨테이너 배포

사용자 요청: `222.zip` 내용에 따라 작업 목록 요약 후 이어서 진행. ZIP의 HTML `EC2 컨테이너 배포`, 순서 13을 전체 읽고 실행했다. 강의 12의 10/10 완료 기록은 이전 구간이며, 아래는 별도 8개 항목 기준이다.

### 작업 목록 및 최종 상태

| 번호 | 작업 | 결과 |
|---|---|---|
| 1 | Compose·배포 버전 설정 준비 | 완료. 기존 compose.ec2.yaml이 강의와 일치하여 유지. .env.deploy 수정 |
| 2 | 기존 업무 환경변수·IPv4 DB 연결 방식 확인 | 완료. 필요한 설정 존재, Supabase Session pooler 5432, sslmode=require 확인. 비밀값 출력 없이 기존 .env 유지 |
| 3 | EC2 상태·역할·작업 폴더 확인 및 파일 전송 | 완료. running/현재 IP/역할 확인. SSH 접속. 서버 폴더 700, .env와 .env.deploy 600. 파일 3개만 scp 전송 |
| 4 | ECR 로그인·Compose 설정 확인 | 완료. sudo docker 로그인 성공, config --quiet 성공, config --images가 두 release-01 ECR 주소 반환 |
| 5 | 이미지 Pull·컨테이너 시작 | 완료. 두 이미지 Pull, up -d --wait 성공. API healthy, 웹 running |
| 6 | 내부·외부 경로·다이제스트 확인 | 부분 완료. 내부·외부 HTTP 모두 200, 정상 상태/버전 및 RepoDigests 일치. 브라우저 도구 차단으로 화면 렌더링 확인만 미완료 |
| 7 | 환경변수 restart/재생성 실습·원복 | 완료. restart 시 release-01 유지, 재생성 시 config-check 반영, 원복·재생성 후 release-01 및 status=ok 확인 |
| 8 | 기록·강의 종료 EC2 중지 | 완료. stop-instances, instance-stopped waiter 및 describe-instances로 stopped 확인. 리소스 보존 |

진행률: 7/8 완료(87.5%), 1/8 부분 완료. 배포 실행과 환경변수 실습은 성공했으나 브라우저 렌더링을 확인하지 못했으므로 강의 전체 100%로 표시하지 않는다. 현재 EC2는 의도적으로 stopped 상태이므로 웹 접속이 중단돼 있다.

### 설정 차이와 수정 내용

- 실제 프로젝트는 `C:\encore\2)meeting-service-deployment`. 기존 사용자 변경인 backend/serve.py, .vscode/, 미추적 compose.ec2.yaml을 보존했다. Compose는 강의 내용 그대로여서 로컬 수정 없음.
- 기존 .env.deploy에 IMAGE_REGISTRY/IMAGE_TAG가 없고 다른 9개 설정이 있어 배포 설정 사전 확인을 중단했다. 비밀값은 출력하지 않았다.
- 기존 .env.deploy를 `.env.deploy.backup-20261127`로 복사해 보존하고 원본 .env.deploy를 아래 두 줄로 변경했다. 두 파일 모두 기존 .gitignore의 `.env.*` 제외 범위다. 업무 설정인 .env는 수정하지 않았다.

```dotenv
IMAGE_REGISTRY=324037277589.dkr.ecr.ap-northeast-2.amazonaws.com
IMAGE_TAG=release-01
```

- 서버 폴더가 없고 컨테이너도 없으며 포트 80이 비어 있음을 먼저 확인했다. 기존 보안 그룹 `sg-0cb9be34dbf332a5e`는 HTTP 80을 이미 허용했다. 보안 그룹/권한 변경 불필요.
- Supabase 공식 연결 문서와 changelog를 확인했다. 기존 연결은 IPv4 서버용 Session pooler 형태와 일치하여 프로젝트·DB·Auth 설정을 새로 만들거나 변경하지 않았다. 참고: https://supabase.com/docs/guides/database/connecting-to-postgres

### 실행 환경·주요 명령과 실제 결과

로컬 PowerShell, 기존 course-deploy 프로필, SSH/PEM을 사용했다. 원격 명령은 ubuntu@3.36.86.199의 `/home/ubuntu/meeting-service-deployment`에서 수행했고 Docker는 강의대로 sudo 권한을 통일했다. .env 값, 비밀키, ECR 비밀번호는 출력하지 않았다.

1. EC2 `describe-instances`, SSH의 `whoami`, `pwd`, `aws --version`, `aws sts get-caller-identity`, `docker compose version`, 컨테이너·포트·폴더 조회: 기존 인스턴스 running, 예상 역할 사용, AWS CLI v2/Compose v5.8.0. 재설치 없음.
2. `mkdir -p`, `chmod 700`으로 작업 폴더 준비 후 scp로 compose.ec2.yaml/.env.deploy/.env 전송. `chmod 600 .env .env.deploy` 후 파일 이름·권한만 확인.
3. `aws ecr get-login-password --region ap-northeast-2 | sudo docker login --username AWS --password-stdin 324037277589.dkr.ecr.ap-northeast-2.amazonaws.com`: Login Succeeded. Docker가 root config.json에 인증 정보를 저장한다는 기본 경고가 있었으며 내용은 출력하지 않았다.
4. `sudo docker compose --env-file .env.deploy -f compose.ec2.yaml config --quiet`, `config --images`: 성공. 전체 Compose 환경 출력은 하지 않았다.
5. 같은 Compose 옵션으로 `pull`, `up -d --wait --wait-timeout 120`, `ps`, `images`: 성공. 네트워크 meeting-service_service, 컨테이너 meeting-service-api-1/meeting-service-web-1 생성. API 호스트 포트는 게시하지 않았고 웹은 0.0.0.0:80->8080.
6. EC2 curl로 `/` HEAD 200, `/api/health` 200 및 `{"status":"ok"}`, `/api/version` 200 및 `{"app_version":"release-01"}` 확인.
7. 로컬 Invoke-WebRequest로 공인 IP의 같은 세 경로 200 확인. HTML에 React root와 module script가 있으며 health/version 응답 일치. 이는 브라우저 JS 실행이나 화면 렌더링까지 확인한 결과는 아니다.
8. 인앱 브라우저와 Chrome 도구로 공인 IP를 열었으나 둘 다 `net::ERR_BLOCKED_BY_CLIENT`. 브라우저 보안 설정을 변경하거나 우회하지 않았다. 로그인·문의·등록·실제 모델 호출은 수행하지 않았다.
9. `docker image inspect --format '{{json .RepoDigests}}'` 결과가 기존 ECR 인덱스 다이제스트와 일치:
   - API: `sha256:50e5947332cea302bee5d567e14b450821c7e19db7743092562386d2a243f38f`
   - 웹: `sha256:179a5d4f1f4072dd276abdbd502db35b633d8cbb4769facd08ebaca9da39c5e2`

### 환경변수 실습

EC2의 Compose APP_VERSION 한 줄만 Python 표준 라이브러리로 편집했다. 이미지 태그와 로컬 Compose는 유지했다.

| 단계 | 명령/설정 | API 응답 |
|---|---|---|
| 시작 | APP_VERSION: ${IMAGE_TAG} | release-01 |
| 파일 변경 | APP_VERSION: config-check, config --quiet | 설정 검사 성공 |
| 재시작 | restart api, healthy 대기 | release-01 |
| 재생성 | up -d --force-recreate --wait --wait-timeout 120 api | config-check |
| 원복 | APP_VERSION: ${IMAGE_TAG}, config --quiet, 같은 재생성 명령 | release-01 |
| 최종 | 내부/외부 health·version 및 ps | status=ok, release-01, API healthy/웹 running |

PowerShell에서 SSH로 여러 줄 스크립트를 전달할 때 마지막 줄에 CR이 붙어 `echo\r`, `compose ps\r` 오류가 각각 발생했다. 해당 시점의 재생성·버전 응답은 성공한 상태였다. 후속 확인을 단일 SSH 명령으로 실행해 성공했고 최종 원복·정상 응답을 확인했다. 애플리케이션 오류로 판단하지 않았다.

### 종료 상태·변경 범위·다음 작업

- 강의의 종료 절차대로 `aws ec2 stop-instances --instance-ids i-05c2c90066ab3ce03` 수행 후 `ec2 wait instance-stopped`, describe-instances에서 `stopped` 확인.
- EBS·이미지·설정·IAM·키·보안 그룹 보존. ECR 이미지 삭제/덮어쓰기, IAM 변경, DB 변경, 보안 그룹 수정 없음. EC2가 중지돼도 보관 비용은 남는다.
- 로컬 변경: .env.deploy 수정, .env.deploy.backup-20261127 생성, 이 로그 갱신. 서버 변경: 작업 폴더·파일 3개·Docker ECR 로그인·다운로드 이미지·Compose 네트워크/컨테이너·인스턴스 중지.
- 이번 요청에 포함된 배포 설정 검사·HTTP 확인·환경변수 실습만 수행했다. 코드 테스트·린트·빌드·커밋·push·PR·병합은 하지 않았다.
- 다음 작업: 사용자 요청 시 기존 EC2 시작 → 현재 공인 IP/상태 확인 → 브라우저로 화면 렌더링 확인. 이어서 도메인/HTTPS 강의가 있으면 그 자료 범위에 따라 진행. 현재는 중지 상태이므로 이전 IP의 접근 가능성을 가정하지 않는다.

### 2026-11-27 — 브라우저 화면 렌더링 추가 확인

사용자 요청으로 EC2 `i-05c2c90066ab3ce03`을 시작했다. 새 공인 IPv4는 `43.201.104.32`였다. Chrome 브라우저 도구는 해당 공인 IP 직접 접속을 `net::ERR_BLOCKED_BY_CLIENT`로 차단했다. 따라서 SSH 로컬 포트 전달(`127.0.0.1:18080` → EC2 `127.0.0.1:80`)로 동일 서버의 웹 화면을 Chrome에서 열었다. 브라우저 접근성 트리와 실제 화면 캡처에서 제목 `모임 · 팀 일정`, 로그인/회원가입 탭, 이메일·비밀번호 입력 필드와 로그인 버튼이 정상 렌더링됨을 확인했다. 로그인·회원가입 제출은 하지 않았다. 이 확인은 웹 페이지 렌더링을 증명하며 공인 IP의 브라우저 직접 접속까지 증명하지는 않는다. 공인 IP의 HTTP 200 응답은 이전 구간에서 별도로 확인했다.

확인 후 EC2를 다시 중지해 AWS 조회 결과 `stopped`를 확인했다. 강의 13 목록의 브라우저 렌더링 확인을 완료했으므로 진행률은 8/8(100%)이다. 현재 EC2는 중지 상태이고 접속할 때의 공인 IP는 다음 시작 시 바뀔 수 있다.

## 2026-12-01 — 첨부 강의 14: ECS·Fargate 배포

첨부 `333.zip`의 `ECS·Fargate 기반 컨테이너 배포` 흐름을 기존 강의 12·13 완료 기록에서 이어 수행했다. EC2·Compose 경로와 이미지 태그는 보존했다. 강의 13 종료 상태대로 EC2는 중지한 상태다.

### AWS 인증과 준비

- 강의 자료의 `aws login --profile course-deploy` 흐름을 사용했다. 별도 Identity Center 사용자명은 필요하지 않았다. STS 확인: 계정 `324037277589`, ARN `arn:aws:iam::324037277589:user/student`.
- 기본 VPC `vpc-020352d4b3147e895`의 퍼블릭 서브넷 중 서로 다른 AZ의 `subnet-09fc38e5f958c22a7`(ap-northeast-2a) 및 `subnet-09fca1c3fca130f48`(ap-northeast-2c)을 사용했다. 기본 라우팅 테이블은 인터넷 게이트웨이 경로를 가진다.
- CloudWatch 로그 그룹 `/ecs/meeting-service`를 만들고 보존 기간을 3일로 설정했다.
- 로컬 `.env`에서 `DATABASE_URL`, `OPENAI_API_KEY` 값을 메모리에서 읽어 SSM Parameter Store의 SecureString으로 등록했다. 값은 콘솔·터미널 출력이나 문서에 남기지 않았다. 파라미터 이름은 `/meeting-service/DATABASE_URL`, `/meeting-service/OPENAI_API_KEY`이며 각각 버전 1이다.
- `meeting-task-execution` 역할과 `meeting-task-runtime` 인라인 정책을 생성했다. ECS Task 신뢰 관계를 계정·리전으로 제한하고, 권한은 ECR의 두 저장소 읽기, 지정 로그 그룹 쓰기, 위 두 SSM 파라미터 읽기로 제한했다.

### 생성한 네트워크·ECS 자원

| 자원 | 설정·식별자 |
|---|---|
| `meeting-alb` 보안 그룹 | `sg-0575b2da52cd0e898`; 인터넷에서 TCP 80 허용 |
| `meeting-task` 보안 그룹 | `sg-0119bb370bf9c9aa4`; `meeting-alb`에서 오는 TCP 8080만 인바운드 허용 |
| Task definition | `meeting-service:1`; Fargate, Linux/X86_64, 0.5 vCPU·1 GiB, `api`·`web` 두 컨테이너 |
| Target group | `meeting-web-blue`; IP 대상·HTTP 8080·`/api/health`·정상 코드 200·등록 취소 지연 30초 |
| ALB | `meeting-alb`; internet-facing IPv4, 선택한 두 퍼블릭 서브넷, HTTP 80 리스너 |
| ECS Cluster/Service | `meeting-cluster` / `meeting-service`; FARGATE 1개 유지, public IP 사용, 배포 회로 차단기/롤백 활성화 |

Task 정의의 계정 ID·일반 설정값은 로컬에서 템플릿에 채웠다. 비밀값은 Task 정의에 넣지 않고 SSM 참조로 연결했다. 실제 루트 `task-definition.json`은 `.gitignore` 처리되어 있으며, 추적 대상은 비밀값 없는 `task-definition.template.json`뿐이다. `.env.deploy`와 EC2 Compose 설정은 수정하지 않았다.

### 검증 결과 및 현재 상태

- ECS Service: `Desired=1`, `Running=1`, `Pending=0`.
- Task `93c2ebdb24d946d99f84fe7e49e876da`: RUNNING. API 컨테이너 HEALTHY, 웹 컨테이너 RUNNING.
- ALB 대상 그룹: Task 사설 IP `172.31.40.244:8080` 상태 healthy.
- ALB DNS: `meeting-alb-1212725102.ap-northeast-2.elb.amazonaws.com`.
- 외부 HTTP: `/api/health` 200 및 `{"status":"ok"}`, `/api/version` 200 및 `{"app_version":"release-01"}`, 웹 루트 200.
- 통합 브라우저에서 제목 `모임 · 팀 일정`, 로그인/회원가입 화면을 렌더링했다.
- CloudWatch 로그 스트림 `ecs/web/93c2ebdb24d946d99f84fe7e49e876da`와 `ecs/api/93c2ebdb24d946d99f84fe7e49e876da` 확인. 웹 요청 로그에 `/api/version` 및 화면 자원 요청 200, API 로그에 `Application startup complete`와 HTTP 200이 기록됐다.

이 체크포인트 당시에는 후속 배포 전략에서 재사용하도록 Fargate Task 1개와 ALB를 유지했다. 강의 15 완료 후 자료의 정리 순서에 따라 삭제했으며, 최종 상태는 아래에 기록한다. EC2는 계속 중지 상태다.

## 2026-12-01 — 강의 15 진행 체크포인트

- 강의 자료의 첫 화면 변경을 `frontend/src/auth/AuthScreen.jsx`에 반영했다.
- `meeting-web:release-02`를 ECR에 게시하고 Task definition `meeting-service:2`를 등록했다.
- `rolling.json`의 ROLLING 설정(최소 정상 100%, 최대 200%, circuit breaker 및 rollback 활성화)을 ECS Service에 적용했다.
- 관찰 스크립트 300회 결과: `release-01` 185회, `release-02` 115회. 교체 중 두 버전이 응답한 뒤 마지막 요청까지 `release-02`로 확인됐다.
- Rolling 배포 완료: `meeting-service:2`, desired 1, running 1, pending 0, rollout `COMPLETED`. ALB `/api/version`도 `release-02`를 반환했다.
- 이어서 자료의 이전 실행 정의 복원 실습을 진행했다. 관찰 300회 중 `release-02` 120회, `release-01` 180회였고, 마지막 요청까지 `release-01`을 확인했다.
- 복원 완료: Service가 `meeting-service:1`로 안정화됐으며 desired 1, running 1, pending 0, rollout `COMPLETED`. ALB `/api/version`은 `release-01`을 반환한다.
- Blue/green용 `meeting-web-green` 대상 그룹, ECS ALB 제어 역할, 가중치 기반 ALB 규칙을 만들고 서비스에 두 대상 그룹을 연결했다.
- Blue/green 배포(`HMZl936W3nMA5HM18fWv2`)가 `SUCCESSFUL`로 완료되어 `release-02`로 전환됐고, 자료의 이전 버전 복원 단계(`MZHcw3NQzMU_iO-hlsb_V`)도 성공해 `release-01` 응답을 확인했다.
- Canary 배포(`GchXbj4MSclU3CJPbY7L5`)는 75/25 가중치 단계 후 100% 새 버전으로 전환되어 `SUCCESSFUL`로 완료됐다. 300회 관찰 결과 `release-01` 25회, `release-02` 275회였고, ALB `/api/version`은 `release-02`를 반환했다.

## 2026-12-01 — 강의 15 비교 자원 정리 완료

강의 자료 위치: **컨테이너 버전 교체와 배포 전략** 단원의 마지막 부분, `복원과 운영 판단` 다음에 있는 **비교 자원의 정리**. 이 절은 강의 15와 Fargate 배포 단원에서 만든 비교 자원을 정리하고, EC2·Compose 흐름으로 돌아가도록 안내한다.

강의의 순서대로 먼저 ECS Service desired count를 0으로 내려 실행 태스크가 모두 종료된 것을 확인한 뒤 Service와 ALB를 삭제했다. 이어 두 Target Group, 빈 ECS Cluster, `meeting-service:1`·`:2` Task Definition, 전용 보안 그룹, Fargate 전용 IAM 역할/정책, CloudWatch 로그 그룹과 SSM 파라미터를 정리했다.

- ECS Service 및 ALB 삭제 완료. Blue/Green Target Group 두 개와 `meeting-cluster` 삭제 완료, Task Definition 1·2는 `INACTIVE`.
- ALB 삭제 직후 Target Group 삭제가 일시적으로 `ResourceInUse`를 반환했다. Listener와 규칙이 이미 없는 것을 확인하고 잠시 후 재시도해 두 그룹 모두 삭제했다.
- Fargate Task/ALB 전용 보안 그룹은 연결된 ENI가 없고 외부 보안 그룹 참조가 없는 것을 확인한 후 삭제했다.
- `meeting-ecs-lb-control` 및 `meeting-task-execution` 역할과 전용 인라인 정책, `/ecs/meeting-service` 로그 그룹, `/meeting-service/DATABASE_URL`·`/meeting-service/OPENAI_API_KEY` 파라미터 삭제 완료. 파라미터 값은 조회하지 않았다.
- 최종 확인: 활성 `meeting-service` Task Definition, ALB, 대상 그룹, 전용 IAM 역할, 로그 그룹, SSM 파라미터가 모두 없다. 해당 Fargate Service와 ALB의 지속 실행 요금은 더 이상 발생하지 않는다. 다른 보존 자원의 비용까지 없다는 의미는 아니다.

자료의 보존 지침에 따라 ECR 이미지는 삭제하지 않았다. 확인 결과 `meeting-api:release-01`, `meeting-web:release-01`·`release-02`가 남아 있다. EC2 `i-05c2c90066ab3ce03`는 중지 상태이며 기존 인스턴스 프로필을 유지한다. `compose.ec2.yaml`, VPC 및 4개 서브넷도 보존했다. 이 리전에는 RDS 인스턴스나 클러스터가 없었고, 데이터베이스 자원은 변경·삭제하지 않았다.
