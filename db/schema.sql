-- =====================================================================
-- Concept Map & Gap Checker: PostgreSQL schema (DESIGN ONLY)
-- Assignment 11.2B. This file is not used by the application yet:
-- the app stores data in JSON files (data/graphs, data/attempts).
-- Target: PostgreSQL 14 or newer.
--
-- Table and column names follow the Pydantic models in app/models/domain.py.
-- Ids are short strings in the app (8 hex characters, or names like
-- 'demo-algorithms' for the demo graphs), so they are VARCHAR(64) here,
-- not UUID. The format rule is the same one the JSON repository uses.
-- =====================================================================

-- ---------------------------------------------------------------------
-- graphs: one concept map
-- ---------------------------------------------------------------------
CREATE TABLE graphs (
    id          VARCHAR(64)  PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT         NOT NULL DEFAULT '',
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT graphs_id_format   CHECK (id ~ '^[A-Za-z0-9_-]{1,64}$'),
    CONSTRAINT graphs_title_len   CHECK (char_length(title) >= 1)
);

-- ---------------------------------------------------------------------
-- nodes: one concept inside a graph
-- ---------------------------------------------------------------------
CREATE TABLE nodes (
    id          VARCHAR(64)  PRIMARY KEY,
    graph_id    VARCHAR(64)  NOT NULL
                REFERENCES graphs (id) ON DELETE CASCADE,
    title       VARCHAR(200) NOT NULL,
    description TEXT         NOT NULL DEFAULT '',
    importance  SMALLINT     NOT NULL DEFAULT 3,

    CONSTRAINT nodes_id_format  CHECK (id ~ '^[A-Za-z0-9_-]{1,64}$'),
    CONSTRAINT nodes_title_len  CHECK (char_length(title) >= 1),
    CONSTRAINT nodes_importance_range CHECK (importance BETWEEN 1 AND 5),
    -- Lets edges and attempts point to "this node in this graph" (composite FK).
    CONSTRAINT nodes_graph_id_id_key UNIQUE (graph_id, id)
);

-- Node titles are unique inside one graph, ignoring upper/lower case
-- (the same rule GraphService.add_node applies).
CREATE UNIQUE INDEX nodes_graph_title_key ON nodes (graph_id, lower(title));

-- ---------------------------------------------------------------------
-- edges: junction table. A row (source, target) means
-- "source is a prerequisite of target". This makes Node <-> Node many-to-many.
-- ---------------------------------------------------------------------
CREATE TABLE edges (
    graph_id VARCHAR(64) NOT NULL,
    source   VARCHAR(64) NOT NULL,
    target   VARCHAR(64) NOT NULL,

    -- A pair can exist only once (the app answers 409 for a duplicate edge).
    PRIMARY KEY (graph_id, source, target),
    -- Both ends must be nodes of the SAME graph.
    CONSTRAINT edges_source_fk FOREIGN KEY (graph_id, source)
        REFERENCES nodes (graph_id, id) ON DELETE CASCADE,
    CONSTRAINT edges_target_fk FOREIGN KEY (graph_id, target)
        REFERENCES nodes (graph_id, id) ON DELETE CASCADE,
    -- A concept cannot be its own prerequisite.
    CONSTRAINT edges_no_self_loop CHECK (source <> target)
    -- NOTE: "no cycles" cannot be written as a CHECK. The application
    -- enforces it with a depth-first search before saving an edge.
);

CREATE INDEX edges_target_idx ON edges (graph_id, target);

-- ---------------------------------------------------------------------
-- questions: a check question attached to one node
-- ---------------------------------------------------------------------
CREATE TABLE questions (
    id             VARCHAR(64) PRIMARY KEY,
    node_id        VARCHAR(64) NOT NULL
                   REFERENCES nodes (id) ON DELETE CASCADE,
    type           VARCHAR(20) NOT NULL,
    text           TEXT        NOT NULL,
    options        JSONB       NOT NULL DEFAULT '[]'::jsonb,   -- list of strings
    correct_answer TEXT        NOT NULL DEFAULT '',
    keywords       JSONB       NOT NULL DEFAULT '[]'::jsonb,   -- list of strings

    CONSTRAINT questions_id_format CHECK (id ~ '^[A-Za-z0-9_-]{1,64}$'),
    CONSTRAINT questions_type_values
        CHECK (type IN ('multiple_choice', 'short_answer', 'self_check')),
    CONSTRAINT questions_text_len CHECK (char_length(text) >= 1),
    CONSTRAINT questions_options_is_array  CHECK (jsonb_typeof(options)  = 'array'),
    CONSTRAINT questions_keywords_is_array CHECK (jsonb_typeof(keywords) = 'array'),
    -- multiple_choice: at least 2 options and the correct answer is one of them.
    -- jsonb_exists(options, x) is the function form of the operator  options ? x
    CONSTRAINT questions_mc_rules
        CHECK (type <> 'multiple_choice'
               OR (jsonb_array_length(options) >= 2
                   AND jsonb_exists(options, correct_answer))),
    -- short_answer and self_check: the reference answer must not be empty.
    CONSTRAINT questions_answer_required
        CHECK (type = 'multiple_choice' OR btrim(correct_answer) <> ''),
    -- Lets attempts check that the node matches the question.
    CONSTRAINT questions_id_node_key UNIQUE (id, node_id)
);

CREATE INDEX questions_node_idx ON questions (node_id);

-- ---------------------------------------------------------------------
-- attempts: one answer given by the student
-- ---------------------------------------------------------------------
CREATE TABLE attempts (
    id          VARCHAR(64) PRIMARY KEY,
    graph_id    VARCHAR(64) NOT NULL
                REFERENCES graphs (id) ON DELETE CASCADE,
    question_id VARCHAR(64) NOT NULL,
    node_id     VARCHAR(64) NOT NULL,
    correct     BOOLEAN     NOT NULL,
    confidence  SMALLINT    NOT NULL,
    "timestamp" TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT attempts_id_format CHECK (id ~ '^[A-Za-z0-9_-]{1,64}$'),
    CONSTRAINT attempts_confidence_range CHECK (confidence BETWEEN 1 AND 5),
    -- The question must belong to this node ...
    CONSTRAINT attempts_question_fk FOREIGN KEY (question_id, node_id)
        REFERENCES questions (id, node_id) ON DELETE CASCADE,
    -- ... and the node must belong to this graph.
    CONSTRAINT attempts_node_fk FOREIGN KEY (graph_id, node_id)
        REFERENCES nodes (graph_id, id) ON DELETE CASCADE
);

-- Mastery is calculated from all attempts of a graph or of a node.
CREATE INDEX attempts_graph_idx ON attempts (graph_id, "timestamp");
CREATE INDEX attempts_node_idx  ON attempts (node_id, "timestamp");
