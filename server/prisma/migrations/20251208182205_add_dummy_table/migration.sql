-- CreateTable
CREATE TABLE "SampleTable" (
    "id" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "phone" TEXT NOT NULL,
    "email" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "SampleTable_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "Dummy" (
    "id" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "Dummy_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "SampleTable_phone_key" ON "SampleTable"("phone");

-- CreateIndex
CREATE UNIQUE INDEX "SampleTable_email_key" ON "SampleTable"("email");
