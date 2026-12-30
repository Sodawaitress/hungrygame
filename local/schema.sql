-- Two halves: what is on the shelf (company, job...) and what you did with it (choice, have_skill...).
-- Safe to run again: it only creates what is missing.
CREATE TABLE IF NOT EXISTS company (
  id          text PRIMARY KEY,
  name        text NOT NULL,
  place       text NOT NULL DEFAULT '',
  scene       text NOT NULL DEFAULT '',
  open        boolean NOT NULL DEFAULT true,          -- still on the page today; never deleted, so old choices keep their company
  first_seen  date NOT NULL,
  last_seen   date NOT NULL
);
CREATE TABLE IF NOT EXISTS job (
  id          text PRIMARY KEY,
  company_id  text NOT NULL REFERENCES company,
  title       text NOT NULL,
  url         text NOT NULL,
  city        text NOT NULL DEFAULT '',
  pay         text NOT NULL DEFAULT '',
  posted      date,
  closes      date,
  open        boolean NOT NULL DEFAULT true,
  first_seen  date NOT NULL,
  last_seen   date NOT NULL
);
CREATE INDEX IF NOT EXISTS job_by_company ON job (company_id) WHERE open;
CREATE INDEX IF NOT EXISTS job_by_closing ON job (closes) WHERE open;
-- chips, chicken, cake, champignon | noexp, skill, visa... | sql, python...
CREATE TABLE IF NOT EXISTS job_tag (
  job_id  text NOT NULL REFERENCES job ON DELETE CASCADE,
  kind    text NOT NULL CHECK (kind IN ('plate', 'mark', 'skill')),
  tag     text NOT NULL,
  PRIMARY KEY (job_id, kind, tag)
);
CREATE INDEX IF NOT EXISTS job_tag_lookup ON job_tag (kind, tag);

CREATE TABLE IF NOT EXISTS job_need (                  -- what each ad asks for, in its own words
  id        text PRIMARY KEY,                          -- same line in the same job, same id
  job_id    text NOT NULL REFERENCES job ON DELETE CASCADE,
  what      text NOT NULL,
  quote     text NOT NULL,                             -- the whole line, when "what" is a part of it
  must      boolean NOT NULL,                          -- false: good to have
  licence   boolean NOT NULL,
  topic     text NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS job_need_by_job ON job_need (job_id);
ALTER TABLE job ADD COLUMN IF NOT EXISTS ad_read boolean NOT NULL DEFAULT false;     -- false: nobody read the ad, which is not "asks for nothing"

CREATE TABLE IF NOT EXISTS choice (                    -- one current answer for each company
  company_id  text PRIMARY KEY REFERENCES company,
  verdict     text NOT NULL CHECK (verdict IN ('like', 'pass')),
  at          timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS choice_reason (
  company_id  text NOT NULL REFERENCES choice ON DELETE CASCADE,
  reason      text NOT NULL,                           -- 'place:Queenstown', 'work:Plants and outdoors'
  at          timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (company_id, reason)
);
CREATE TABLE IF NOT EXISTS choice_event (              -- every change of mind, written by the trigger below, never edited
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  company_id  text NOT NULL,
  was         text,
  became      text,
  at          timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS have_skill (skill text PRIMARY KEY, at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS tracked_job (
  job_id   text PRIMARY KEY,                           -- no foreign key: a saved ad may be gone before the database ever saw it
  title    text NOT NULL,
  company  text NOT NULL,
  url      text NOT NULL,
  stage    smallint NOT NULL DEFAULT 0 CHECK (stage BETWEEN 0 AND 9),
  saved    date NOT NULL,
  since    date NOT NULL
);
ALTER TABLE tracked_job ADD COLUMN IF NOT EXISTS super boolean NOT NULL DEFAULT false;         -- a super like
ALTER TABLE tracked_job ADD COLUMN IF NOT EXISTS then_job text NOT NULL DEFAULT '';   -- where to go next if nobody answers
CREATE TABLE IF NOT EXISTS week_plan (
  week   date PRIMARY KEY CHECK (extract(isodow FROM week) = 1),       -- always a Monday
  days   text[] NOT NULL DEFAULT '{}',
  place  text NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS week_job (week date NOT NULL REFERENCES week_plan ON DELETE CASCADE, job_id text NOT NULL, PRIMARY KEY (week, job_id));
CREATE TABLE IF NOT EXISTS my_plate (job_id text NOT NULL, plate text NOT NULL, PRIMARY KEY (job_id, plate));
CREATE TABLE IF NOT EXISTS my_plate_none (job_id text PRIMARY KEY);   -- "none of these" is an answer too
CREATE TABLE IF NOT EXISTS project_step (project text NOT NULL, step smallint NOT NULL, PRIMARY KEY (project, step));

-- What you have done, in your own words, and what you wrote with it. Only on this computer.
CREATE TABLE IF NOT EXISTS experience (
  id      text PRIMARY KEY,
  topic   text NOT NULL,
  did     text NOT NULL,
  how     text NOT NULL DEFAULT '',
  result  text,                                        -- null: you said you do not know
  at      date NOT NULL
);
CREATE TABLE IF NOT EXISTS experience_answer (experience_id text NOT NULL REFERENCES experience ON DELETE CASCADE, step smallint NOT NULL, question text NOT NULL, answer text NOT NULL, PRIMARY KEY (experience_id, step));
CREATE TABLE IF NOT EXISTS experience_need (experience_id text NOT NULL REFERENCES experience ON DELETE CASCADE, need_id text NOT NULL, pos smallint NOT NULL, PRIMARY KEY (experience_id, need_id));   -- which demand it answers; ads go, answers stay
CREATE TABLE IF NOT EXISTS no_answer (topic text PRIMARY KEY, state text NOT NULL CHECK (state IN ('none', 'later')), at date NOT NULL, companies integer NOT NULL);
CREATE TABLE IF NOT EXISTS my_need (                   -- demands you pasted from an ad nobody may read automatically
  id      text PRIMARY KEY,
  job_id  text NOT NULL,
  pos     smallint NOT NULL,
  what    text NOT NULL,
  quote   text NOT NULL,
  must    boolean NOT NULL,
  topic   text NOT NULL
);
CREATE TABLE IF NOT EXISTS draft (
  job_id   text NOT NULL,
  need_id  text NOT NULL,
  body     jsonb NOT NULL,                             -- first and second version, and the one question between them
  at       date NOT NULL,
  PRIMARY KEY (job_id, need_id)
);
CREATE TABLE IF NOT EXISTS work_day (job_id text NOT NULL, day date NOT NULL, PRIMARY KEY (job_id, day));
CREATE TABLE IF NOT EXISTS put_aside (company_id text PRIMARY KEY, at date NOT NULL);          -- liked, but not now; comes back later
CREATE TABLE IF NOT EXISTS training (one boolean PRIMARY KEY DEFAULT true CHECK (one), started date NOT NULL);

CREATE OR REPLACE FUNCTION note_choice() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'UPDATE' AND NEW.verdict = OLD.verdict THEN RETURN NULL; END IF;
  INSERT INTO choice_event (company_id, was, became) VALUES (
    CASE WHEN TG_OP = 'DELETE' THEN OLD.company_id ELSE NEW.company_id END,
    CASE WHEN TG_OP <> 'INSERT' THEN OLD.verdict END,
    CASE WHEN TG_OP <> 'DELETE' THEN NEW.verdict END);
  RETURN NULL;
END $$;
CREATE OR REPLACE TRIGGER choice_noted AFTER INSERT OR UPDATE OR DELETE ON choice FOR EACH ROW EXECUTE FUNCTION note_choice();

-- What your reasons say so far, with the evidence: the start of US-07
CREATE OR REPLACE VIEW reasons_so_far AS
SELECT split_part(r.reason, ':', 1) AS about, substr(r.reason, strpos(r.reason, ':') + 1) AS what,
       count(*) FILTER (WHERE c.verdict = 'like') AS liked, count(*) FILTER (WHERE c.verdict = 'pass') AS passed,
       array_agg(co.name ORDER BY c.at) AS companies
FROM choice_reason r JOIN choice c USING (company_id) JOIN company co ON co.id = c.company_id
GROUP BY 1, 2;

-- Of the jobs you sent, how many answered: the numbers that count
CREATE OR REPLACE VIEW answers AS
SELECT count(*) AS sent, count(*) FILTER (WHERE stage >= 3) AS answered, count(*) FILTER (WHERE stage IN (4, 5)) AS interviews,
       count(*) FILTER (WHERE stage = 2 AND since <= current_date - 21) AS silent
FROM tracked_job WHERE stage >= 2;
